import numpy as np
import policy_run as pr
from conftest import WINNER, NOTHING
from rules import TESTS, LO, FUTURES, SHARES, TARGET, DECISIONS
from policy import action, in_world, choose
from engines import scalar, played


def test_paired_acceptance(kit):
    e = kit.rec.evening(TESTS[0])
    car = np.arange(len(e.c))
    to = e.c[:,:4]
    a,b = pr.accept(e,LO,(car,to),50)
    x,y = pr.accept(e,LO,(car[::2],to[::2]),50)
    assert np.array_equal(x,a[a%2==0]) and np.array_equal(y,b[a%2==0])
    assert 0 < len(a) < len(car)


def test_execution(kit):
    d = TESTS[0]
    h = kit.past[d]
    day,e,c = kit.rec.day(d),kit.rec.evening(d),kit.city
    pr.HISTORY = h
    with pr.st.pool(1) as pool:
        card = pr.Card(c)
        def run(v,h,target,plain):
            free,flow,loss = pr.predict(v,h,target,pool,card,plain)
            if v.t == LO:
                which,worlds = kit.futures(v,FUTURES)
                for k,s in enumerate(SHARES):
                    for f,w in enumerate(worlds):
                        wait,_,_,counts,_ = scalar(c,w,in_world(w,action(flow,s)))
                        assert loss[k,f] == (wait+v.past[1])/(w.scored().sum()+v.past[0])
                        if k==0:
                            assert np.array_equal(counts,free[f])
            if not plain:
                loss[3] = -1  # force orders, so a policy silently doing nothing fails
            return free,flow,loss
        result = pr.evaluate(c,e,day,h,WINNER,run)
        card.close("synthetic")
    assert len(result["confidence"]) == 3
    for rate in (100,50):
        path = []
        for t in DECISIONS:
            x = result["decisions"][f"{rate}-{pr.st.clock(t)}"]
            car,to = np.array(x["cars"],int),np.array(x["to"]).reshape(-1,4)
            state = played(c,e,t,path)[0]
            assert np.isin(car,state["idle"]).all()
            if len(car):
                path.append((t,car,to))
        row = result["paths"][f"replan{rate}"]
        assert row["moves"] == sum(len(m[1]) for m in path) > 0
        assert row["seconds"] == sum(v.sum() for v in played(c,e,TARGET,path)[1])
        assert row["idle"] != [] and row["requests"] == result["paths"]["stay"]["requests"]
    assert result["paths"]["stay"]["seconds"] == 0
    assert result["paths"]["once100"]["moves"] == result["decisions"]["100-1700"]["accepted"]
    assert result["paths"]["once50"]["moves"] == result["decisions"]["50-1700"]["accepted"]
