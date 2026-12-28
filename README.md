# rideshare-simulator-nyc

[Open the interactive website](https://psuresh139.github.io/rideshare-simulator-nyc/)

What does Manhattan lose because its ride-hail drivers are split between two apps?

This project replays 118 real weekday evenings, using every Uber and Lyft trip on public record, under different rules. Riders, times, places, trip lengths and driver pay come from the records. The number of cars and where they wait do not exist in any public record, so they are modelled and then varied.

![The page: every simulated car and missed rider on 6 February 2024](docs/img/page.png)

## What we found

1. **The split always costs rides.** On an average evening 84 to 301 fewer people get a car between 17:00 and 19:00, out of about 31,000 who ask. The loss was above zero at every fleet size from 2,000 to 10,000 cars, and in all 24 runs with one assumption changed.
2. **It costs most in the middle.** The loss peaks at about 6,000 cars. With fewer, every car is busy either way. With more, a spare one is usually close. We did not predict this.
3. **How long riders will wait matters most.** If they give up after 5 minutes instead of 10, the loss goes from 290 to 608 at 7,000 cars and from 84 to 392 at 10,000.
4. **A new driver can add far less than they earn.** Ten new drivers make 26 to 30 trips. The city gains 26 rides if 5,000 cars are out, 14 at 7,000 and only 1 at 10,000.
5. **Some answers flip with the number of cars.** Refusing trips over 20 minutes pays when cars are scarce and costs when they are plentiful. Moving ten drivers to a better area helps at 7,000 and 10,000 cars. At 5,000 the best moves added nothing.
6. **Sending drivers new orders every ten minutes cuts waiting, but simulating the future did not beat a simple rule.** This was tested once, on eight Fridays in September and October 2024 with 7,000 cars.

| Against free drivers staying put | Seconds saved per request | Hours driven empty per evening |
|---|---|---|
| One plan at 17:00 | 2.7 | 92 |
| New GPU plan every ten minutes | 11.0 | 281 |
| Simple rule every ten minutes | 13.8 | 742 |

The GPU planner failed its test. It passed two of three checks, but its forecast range held the true number of free cars 90.13% of the time against a limit of 90%. Its gain also depends on fleet size. See `experiments/steering-gpu/RESULTS.md`.

![Rides lost to the split at each fleet size, highest at 6,000 cars, with simulated and recorded waits below](docs/img/results.png)

Public records cannot say how many cars were out. The size that best matches recorded waits, 5,000, would leave 19% of riders without a car, and everyone on record got one. So we show several sizes and never pick one.

Open `site/index.html` in a browser for the full story, with maps you can change. It needs no server.

## Try it

One evening replays in a few seconds on a laptop and must match the published numbers exactly.

```bash
pip install -r requirements.txt
python replay.py                     # 14 May 2024
python replay.py 2024-10-09 10000    # another evening, another fleet size
```

```
2024-05-14, 7,000 starting cars, 31,072 requests from 17:00 to 19:00

                               rides  published   median pickup
two apps                      28,850     28,850           259 s
half the drivers on both      29,144     29,144           249 s
one pool                      29,191     29,191           238 s
```

You need Python 3.12 or newer and a C++ compiler. It has been run on an Apple laptop and on Linux.

## What is real and what is modelled

| From public records | Modelled |
|---|---|
| Every trip's time, start and end area, length, duration, pay and app | How many cars are out, and where they are at 16:00 |
| Trips into and out of Manhattan, including the three airports | Which kerb within an area |
| Streets, one-way directions, travel speeds by hour and area | Who gets which car: every 10 seconds, as many riders as possible, then the shortest pickups |
| | Riders give up after 10 minutes, and no pickup is longer than 8 |

Three limits matter most:
- **Requests that never became trips are not on record.** Demand here means trips that happened.
- **This does not measure how Uber or Lyft performed.** Their names only mark which cars a rider could be given.
- **Riders and drivers do not react.** Nobody switches app, and prices do not move.

## How it was checked

- **Predictions came first.** Each study's questions, judging rule and pass mark were written and hashed before its runs. See `docs/planning/`. Changes made later are dated in the same files, including mistakes.
- **Results that failed are kept.** One of ten predictions came out backwards. Two more held at 7,000 and 10,000 cars but not at 5,000. Two GPU tests of where to send free cars each missed a mark set in advance.
- **A separate referee.** `tests/test_dispatch.py` rebuilds every car's movements from the engine's log and confirms that each pickup was allowed. At sampled moments scipy confirms that no better assignment existed.
- **Every number on the site** is compared with its source, and the main results are worked out again from the raw replays: `python site/tools/check.py`.
- **March and April 2024 have never been opened.** They are kept for one final test.

## Where things are

| Folder | What it holds |
|---|---|
| `site/` | The website and the packed results behind it |
| `src/manhattan_matching/moves/moves.cpp` | The simulator. The matcher is in `thickness/engine.cpp` |
| `src/manhattan_matching/gates/` | The 118-evening study: cleaning, building an evening, running, judging |
| `experiments/tenx/` | A version of the simulator that is 13 times faster with identical output |
| `experiments/fleet-gpu/` | A GPU search for where cars should wait at 17:00, and why driving there did not pay |
| `experiments/steering-gpu/` | A GPU planner that sends free cars new orders every ten minutes, against a simple rule |
| `docs/planning/` | Protocols, amendments and hashes |
| `reports/` | Results, including every replay of the 118-evening study as compressed tables |
| `inputs/` | The street network, fitted speeds and three sample evenings |

## The full study

`study.sh` downloads the ten public months, checks their hashes and runs each part. It needs a Linux machine with AVX2, about 16 threads and 8 GB of memory. `./study.sh data` comes first, then `./study.sh check`.

## Sources

Trip records: [NYC Taxi and Limousine Commission](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page). Streets and buildings: [NYC Open Data](https://opendata.cityofnewyork.us/). This project is not affiliated with Uber, Lyft or the City of New York.

## License

The project code is available under the [MIT License](LICENSE). Third-party data remains subject to its source terms.

The bundled Overpass font is distributed under the [SIL Open Font License](site/fonts/OFL.txt).
