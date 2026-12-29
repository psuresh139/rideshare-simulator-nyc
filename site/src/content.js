// Words and numbers for the lower half of the page. tools/check.py compares the numbers with the study files.
{
const M = LAB.moves, f = (v, d = 2) => v.toFixed(d), k = v => Math.round(v).toLocaleString('en-US'), to = (q, d = 2) => `[${f(q[0], d)} to ${f(q[1], d)}]`;
const changed = [...M.sure.limits, ...M.sure.starts].map(v => v.rides);
LAB.content = {
  cases: [[10291, 'Two riders, one car'], [10703, 'Two cars, both on the other app'], [10781, 'Blocked, then rescued'], [19710, 'A crowd of 21'], [11365, 'No car nearby']],
  reasons: [[2158, 'Too few cars to go round', 'Cars were close enough, but more riders needed them than there were cars.'], [564, 'Right place, wrong app', 'Every car close enough was working for the other app.'], [439, 'Nothing nearby', 'No free car could reach them within eight minutes.']],
  ledger: [
    ['On record', [['Who asked, when and where', 'Every completed trip, to the second, by neighbourhood. No addresses.'], ['Which app they used', 'Uber or Lyft, as filed with the city.'], ['The trip itself', 'How long it took, how far it went and what the driver was paid.'], ['The city', 'Street centre lines, directions and building outlines.']]],
    ['Worked out from the record', [['Driving speed', 'Fitted to recorded trips, by area and hour.'], ['Who leaves Manhattan and who comes in', 'Counted at each gate: the outer boroughs, three airports and out of town. How often a car returns with a rider, how long it takes and where it arrives.'], ['Pay by length of trip', 'Averaged from what drivers were paid.']]],
    ['Simulated or assumed', [['The cars', 'Where they wait and which one answers. How many are out is not public, and the clues disagree, so we run several sizes and show each.'], ['Who gets which car', 'Our dispatch rule, not either company’s.'], ['Every missed ride', 'In life all of these people got a trip. Those who gave up were never recorded.'], ['What drivers choose', 'Moving, refusing trips and using both apps are “what if” settings.'], ['Empty cars coming home', 'We know how many are missing at each gate, not when each one returns.'], ['The exact kerb', 'A random spot in the right neighbourhood.']]],
  ],
  work: [
    { name: 'Manhattan with its borders measured', fig: k(Object.values(M.runs).reduce((a, b) => a + b)), unit: 'runs over 118 evenings',
      what: 'Traffic in and out comes from the records at seven gates, three of them airports: how often a car returns with a rider, how long it takes and where it arrives. Every main result was then run again at other fleet sizes, with new random draws and with each assumption changed.',
      hard: 'The rules were written before the results, and 94 of the evenings were new. A rewritten replay engine did the later studies, about 13 times faster per replay in a one-core test. Its output matched the original byte for byte on ten evenings, and a separate Python referee confirms every pickup of an evening was allowed.', stack: 'C++, Python, DuckDB, AVX2', path: 'src/manhattan_matching/gates, experiments/tenx' },
    { name: 'A dispatch simulator for all of Manhattan', fig: '39 million', unit: 'trip records reconciled',
      what: 'An event engine that moves thousands of cars over 12,251 directed street segments and solves an exact assignment every ten seconds. Cars wait where trips end, leave the island and come back.',
      hard: 'Trip times land within 14.8% of recorded medians, against 25.7% for one citywide speed. The same inputs give the same event log, hash for hash, on a Mac and a Linux machine.', stack: 'C++, Python, DuckDB', path: 'src/manhattan_matching/split' },
    { name: 'A checkable reason for every missed ride', fig: '3,161', unit: 'proofs, all verified',
      what: 'Turns “no car available” into a certificate built on Hall’s theorem. It also prices one more car on any street, including the case where it helps a rider it cannot reach by freeing up someone else’s.',
      hard: 'A separate program rebuilt 3.14 million rider and car pairs from the raw log and agreed on every explanation. The one-more-car formula matched brute force on 19,683 small graphs.', stack: 'C++, graph theory, SciPy as referee', path: 'src/manhattan_matching/thickness' },
    { name: 'A GPU engine for matching and street value', fig: '41×', unit: 'faster on the citywide sweep', bars: true,
      what: 'CUDA kernels that score 428 million rider and location pairs across 9,321 pieces of street, and count matches on 10.8 million altered graphs.',
      hard: 'Every one of 20,160 sampled answers agrees with SciPy. The slow case is reported too: for a single graph the CPU wins.', stack: 'CUDA, C++, RTX 3060', path: 'src/manhattan_matching/thickness/spatial.cu' },
    { name: 'A GPU search for where cars should wait', fig: '196,608', unit: 'evenings scored on the GPU',
      what: 'Tests 16,384 ways to spread the fleet at 17:00, on twelve evenings each. If cars could appear in the best places, each rider would wait 21 seconds less. Once they have to drive there it is 6 seconds, no better than two simple rules.',
      hard: 'The question, the data split and the pass marks were fixed first, and the driving test failed them. A memory fault was found along the way, so the whole search was run again before anything was judged.', stack: 'CUDA, C++, Python', path: 'experiments/fleet-gpu' },
    { name: 'A planner that steers cars all evening', fig: '64', unit: 'futures tried before every round of orders',
      what: 'Every ten minutes it forecasts where cars will come free, plays out each option on the GPU and sends orders. Over eight later Fridays it saved 11 seconds per request for 281 hours of empty driving an evening. A simple rule saved 13.8 seconds for 742.',
      hard: 'The final Fridays were run once, after a separate review of the code and rules. The planner failed: its forecast range held the true number 90.13% of the time, against a limit of 90%.', stack: 'CUDA, C++, Python', path: 'experiments/steering-gpu' },
    { name: 'A controlled test of market fragmentation', fig: '2,277', unit: 'simulation runs',
      what: 'Paired runs of the same evenings under one pool, two apps, half-shared drivers and random cuts, across eight fleet sizes.',
      hard: 'Fleet size, seeds and thresholds were all varied. Splitting cost riders 10 to 20 seconds of average wait and 0.6 to 0.9 rides per hundred at every size tried.', stack: 'Experiment design, paired bootstrap', path: 'reports/split' },
    { name: 'A counterfactual lab for single decisions', fig: '2,904', unit: 'what-if replays',
      what: 'Forks an evening at an exact second, adds one car or ten, or changes one rule, then tracks every rider who gains or loses a trip as a result.',
      hard: 'With no change, a fork reproduces the original log exactly, so any difference comes from the change itself.', stack: 'C++, Python', path: 'src/manhattan_matching/thickness/fork.cpp' },
    { name: 'The city in 3D, in a browser, with no libraries', fig: '44,489', unit: 'buildings, drawn in raw WebGL',
      what: 'A playable map of the whole evening. Fall from the skyline to one rider, lift them into the matching graph, drag a divider to compare two rules.',
      hard: 'Cars follow real street paths. The next turn between any two of 6,387 corners is packed into four bits, so 66 full evenings open from a folder with no server.', stack: 'WebGL, JavaScript', path: 'experience' },
    { name: 'A dispatch policy campaign that said no', fig: '10,572', unit: 'runs, and no policy adopted',
      what: 'An earlier eight-zone world for testing batching, risk scoring and look-ahead rules against a plain five-second dispatch.',
      hard: 'Rules that favour shorter trips raised overall completion but took rides from long ones. The best candidates broke a limit fixed in advance, so the baseline stayed.', stack: 'Python, pre-set gates, Holm correction', path: 'reports/DISPATCH_TARGET_CONFIRMATION_REVIEW.md' },
    { name: 'A market with drivers who respond', fig: '972', unit: 'scenario replays',
      what: 'Lets riders react to price and wait, and lets drivers switch apps, then runs until the market settles.',
      hard: 'Every elasticity is an assumption and labelled as one. A control run showed the switching rule can amplify pure noise, and the page says so.', stack: 'Fixed-point iteration, Python', path: 'reports/thickness/behavior.html' },
  ],
  // The first four rows come from the older 4,000-car model. The last five come from the 118-evening one, judged at 10,000 cars and repeated at two smaller sizes.
  tests: [
    ['Held', 'Splitting riders by app costs more matches than removing as many links at random', '7.1 more lost over an evening’s 24 snapshots [4.3 to 9.8]', 'yes'],
    ['Reversed', 'Areas short of cars suffer most from the split', 'They suffer least: 1.2 fewer misses per 100 waiting [0.6 to 1.6]', 'no'],
    ['Held', 'One moment ranks areas like the full two hours', 'Rank agreement 0.64 against a bar of 0.50. At 6,000 cars it drops to 0.46', 'yes'],
    [M.p5.verdict === 'held' ? 'Held' : 'Not held', 'Most of what one extra car changes is reshuffling', `Moving an existing car to another kerb spreads the count ${f(M.p5.share)} as much as adding one ${to(M.p5.interval)}, against a bar of 0.50`, M.p5.verdict === 'held' ? 'yes' : 'no'],
    ...[
      ['ten', 'New drivers make more trips than the city gains', a => `${f(a.ten.ratio)} rides gained per trip driven ${to(a.ten.interval)}`, a => f(a.ten.ratio)],
      [null, 'One pool completes more rides than two apps', () => `${k(M.g2.rides.mean)} more rides an evening ${to(M.g2.rides.interval, 0)}`, (a, s) => k(M.sure.fleets[s].rides)],
      ['g3', 'Ten cars that never arrive cost the city less than the rides they would have made', a => `${f(a.g3.new.ratio)} rides lost per trip not driven ${to(a.g3.new.interval)}`, a => f(a.g3.new.ratio)],
      ['g4', 'A move is worth the gain at one end less the loss at the other', a => `Slope ${f(a.g4.slope)} ${to(a.g4.interval)}, where 1 is exact`, a => f(a.g4.slope)],
      ['g5', 'A well-chosen move pays for its own drive', a => `${f(a.g5.new.mean, 1)} rides per ten cars ${to(a.g5.new.interval, 1)}, on evenings that did not choose the moves`, a => f(a.g5.new.mean, 1)],
    ].map(([key, t, long, short]) => {
      const q = key ? M.at[M.main][key] : M.g2, rest = M.sizes.filter(s => s !== M.main).reverse();
      return [q.verdict === 'held' ? 'Held' : q.verdict === 'reversed' ? 'Reversed' : 'Not held', t, `${long(M.at[M.main])}. ${rest.map(s => `${short(M.at[s], s)} with ${k(s)} cars${key && M.at[s][key].verdict !== 'held' ? ', where it did not hold' : ''}`).join(', ')}${key === 'ten' ? '. The first try, on 12 evenings in the older model, gave 0.79 [0.56 to 1.03] and could not settle it' : ''}`, q.verdict === 'held' ? 'yes' : 'no'];
    }),
    [M.sure.verdict === 'held' ? 'Held' : 'Not held', 'The split costs rides whichever assumption we change', `The loss is above zero in all ${changed.length} versions with one assumption changed, from ${k(Math.min(...changed))} to ${k(Math.max(...changed))} rides an evening`, M.sure.verdict === 'held' ? 'yes' : 'no'],
  ],
  done: ['Traffic in and out of Manhattan, measured at each gate', 'What a new driver adds, settled on 94 new evenings', 'Fleets from 2,000 to 10,000 cars, and every main assumption changed in turn', 'Moving ten drivers between any two areas, and more than a thousand at once', 'New orders for free drivers every ten minutes, tested on eight later Fridays', 'Driver pay by length of trip and by where it ends', 'Exact matching, checked against brute force, and a GPU engine for street value'],
  part: ['Letting drivers join and leave as pay changes, to see what keeps supply steady.'],
  open: ['A forecast of months the model has never seen. March and April 2024 are untouched for this.', 'The January 2025 congestion toll and the 2025 driver pay rule as natural experiments.', 'Black, XL and other tiers. The records do not label them.', 'A subscription app such as Empower.'],
};
}
