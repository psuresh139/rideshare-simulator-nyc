"""The rollouts: scalar against a slow reference, the card's code against the scalar, and sending nothing against the untouched engine.
Each rule is then broken on purpose, and the same comparison must fail."""
import ctypes as ct
import os
import signal
import subprocess

import numpy as np
import pytest
from conftest import CODE, HERE, NOTHING, ROOT

import engines
import gpu
import reference
from rules import HI, LO, STOP, TARGET


def against_reference(kit, lib=None):
    """Number of riders, waits, counts or drives on which the scalar rollout and the slow reference differ."""
    wrong = moved = shifted = 0
    for w, moves in kit.cases():
        stay = None
        for m in moves:
            wait, served, log, free, drive = engines.scalar(kit.city, w, m, lib)
            total, record, seen, far = reference.rollout(kit.city, w, m, STOP, TARGET, LO, HI)
            want = np.full_like(log, -1)
            for i, x in record.items():
                want[i] = x
            count = np.zeros_like(free)
            for (a, z), k in seen.items():
                count[a, kit.city.IX[z]] = k
            wrong += int((log != want).any(1).sum()) + int(wait != total) + int((free != count).sum()) + int((drive != far).sum())
            stay = log if stay is None else stay
            moved, shifted = moved + len(m[0]), shifted + int((log != stay).any(1).sum())
    assert moved > 20 and shifted > 50            # the moves are real and change the evening
    return wrong


def sabotage(name, old, new, build):
    """Compile a copy of a source file with one line changed."""
    text = build.read_text()
    assert text.count(old) == 1, f"{name}: the line to break was not found once"
    src = ROOT / f"broken-{name}.cpp"
    src.write_text(text.replace(old, new))
    so = ROOT / f"broken-{name}.so"
    subprocess.run(["c++", "-std=c++17", "-O2", "-ffp-contract=off", "-shared", "-fPIC", f"-I{HERE}/fake", str(src), "-o", str(so)], check=True, capture_output=True)
    return so


def test_scalar_matches_reference(kit):
    assert against_reference(kit) == 0


@pytest.mark.parametrize("name, old, new", [
    ("tie", "eta<near)){best=j;", "eta<=near)){best=j;"),
    ("instant-arrival", "if(drive[m]>0){idle[j]=0;coming[j]=1;}", ""),
    ("oldest-first", "for(int i:waiting){", "for(size_t q=waiting.size();q-->0;){int i=waiting[q];"),
], ids=["tie rule", "instant arrival", "newest first"])
def test_broken_scalar_is_caught(kit, name, old, new):
    lib = ct.CDLL(str(sabotage(name, old, new, CODE / "rollout.cpp")))
    lib.rollout.argtypes = engines.S.rollout.argtypes
    assert against_reference(kit, lib) > 0


def against_scalar(kit, so, order=0, slice_=30, n=2, times=(0, 6, 11)):
    """Riders, waits and counts on which the card's code and the scalar rollout differ, over many futures in one batch."""
    old = gpu.os.environ["STEER_GPU_LIB"]
    gpu.os.environ["STEER_GPU_LIB"] = str(so)
    try:
        card = gpu.Card(kit.city)
    finally:
        gpu.os.environ["STEER_GPU_LIB"] = old
    ct.c_int.in_dll(card.G, "fake_order").value = order
    cases = list(kit.cases(n, times))
    packs, roll, kerbs, at = [gpu.pack(kit.city, w) for w, _ in cases], [], [], 0
    b = gpu.Batch(packs, sum(len(m[0]) for _, moves in cases for m in moves))
    for i, (w, moves) in enumerate(cases):
        for m in moves:
            roll.append((i, gpu.orders(packs[i], kit.city, (w.car[m[0]], m[1]))[0], at))
            kerbs.append(m[1])
            at += len(m[1])
    with card:
        b.upload(card)
        b.kerbs(kit.city, np.vstack(kerbs))
        wait, served, free, _, tr = b.run(roll, trace=True, slice_=slice_)
        again = b.run(roll[:5], slice_=slice_)[0]                     # working memory is reused, not cleared
    card.G.gpu_drop(1)
    assert ct.c_longlong.in_dll(card.G, "fake_live").value == 0      # everything allocated was freed, guards intact
    wrong, k = int((again != wait[:5]).sum()), 0
    for i, (w, moves) in enumerate(cases):
        for m in moves:
            total, got, log, count, _ = engines.scalar(kit.city, w, m)
            wrong += int((b.log(i, tr[k]) != log).any(1).sum()) + int(wait[k] != total) + int(served[k] != got) + int((free[k][:, :kit.city.NZ] != count).sum()) + int(free[k][:, kit.city.NZ:].sum())
            k += 1
    return wrong


@pytest.mark.parametrize("order, slice_", [(0, 30), (1, 7), (2, 2000)])
def test_card_code_matches_scalar(kit, order, slice_):
    """Lanes taking turns forward, backward and at random. A missing sync shows up as a wrong answer in one of them."""
    assert against_scalar(kit, ROOT / "lib/fake_gpu.so", order, slice_) == 0


def agrees(kit, so, order):
    """The comparison in a child process, because the stand-in card stops the whole process when lanes fall out of step."""
    pid = os.fork()
    if pid == 0:
        try:
            os.dup2(os.open(os.devnull, os.O_WRONLY), 2)
            os._exit(int(against_scalar(kit, so, order, n=1, times=(6,)) > 0))
        except BaseException:
            os._exit(2)
    status = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    assert status in (0, 1, -signal.SIGABRT), f"the comparison itself failed: {status}"
    return status == 0


@pytest.mark.parametrize("name, old, new, order", [
    ("card-instant", "if(k==0) put(c,to[i]);", "if(k>=0) put(c,to[i]);", 0),
    ("card-sync", "spare[spares++]=c; bc[b]=bh[b]>=0?32:0;}\n            }\n            __syncthreads();", "spare[spares++]=c; bc[b]=bh[b]>=0?32:0;}\n            }", 1),
    ("card-count", "if(k==w.count){", "if(k==w.count+1){", 0),
], ids=["instant arrival", "missing sync", "late count"])
def test_broken_card_code_is_caught(kit, name, old, new, order):
    assert agrees(kit, ROOT / "lib/fake_gpu.so", order)
    assert not agrees(kit, sabotage(name, old, new, ROOT / "lib/rollout_cu.cpp"), order)


def nothing_differs(kit, share):
    """Riders whose record changes when `share` percent of the flow is sent, against engines that know nothing about moves."""
    wrong, index = 0, (0, 25, 50, 100).index(share)
    for w, moves in kit.cases():
        exact = engines.exact(kit.city, w, [moves[index]], logs=True, fast=False)[2][0]
        wrong += int((exact != engines.untouched(kit.city, w)).any(1).sum())
        plain = np.zeros((len(w.r), 6))          # step 1's scalar greedy with no layout
        taste, none, place = np.ones(len(w.c)), np.zeros(1, np.int32), np.zeros((1, 4))
        g = engines.X.greedy
        g.argtypes, g.restype = [ct.c_int] * 3 + [ct.c_void_p] * 5 + [ct.c_int] * 3 + [ct.c_void_p, ct.c_int] + [ct.c_void_p] * 3, None
        p = engines.ptr
        g(len(w.r), len(w.c), len(kit.city.arrive), p(kit.city.arrive), p(kit.city.road), p(w.r), p(w.c), p(taste), w.t, w.t, STOP - 610, p(w.away), 0, p(none), p(place), p(plain))
        wrong += int((engines.scalar(kit.city, w, moves[index])[2] != plain[:, :3]).any(1).sum())
    return wrong


def test_sending_nothing_is_doing_nothing(kit):
    assert nothing_differs(kit, 0) == 0
    assert nothing_differs(kit, 25) > 0           # the comparison notices a flow


def test_nothing_after_the_end_matters(kit):
    """A rollout that ignores riders and arrivals after 21:10 gives every scored rider the same record."""
    import policy
    keep, policy.STOP, engines.STOP = policy.STOP, policy.STOP + 900, STOP
    try:
        w = next(kit.cases(1, (6,)))[0]
    finally:
        policy.STOP = keep
    late = w.r[:, 8] >= STOP
    assert late.any()
    engines.STOP = STOP + 900
    try:
        long = engines.scalar(kit.city, w, NOTHING)
    finally:
        engines.STOP = STOP
    short = policy.World(w.t, w.c, np.ascontiguousarray(w.r[~late]), w.away[~late], w.speed, w.car, w.source)
    cut = engines.scalar(kit.city, short, NOTHING)
    s = short.scored()
    assert long[0] == cut[0] and np.array_equal(long[2][:len(s)][s], cut[2][s])


def test_a_busy_car_cannot_be_sent(kit):
    w = next(kit.cases(1, (6,)))[0]
    busy = np.flatnonzero(w.c[:, 4] > w.t)[:1].astype(np.int32)
    with pytest.raises(ValueError):
        engines.scalar(kit.city, w, (busy, w.c[:1, :4].copy()))
