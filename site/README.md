# rideshare-simulator-nyc

The public face of the study. Open `index.html` in a browser. No server, build step or network needed.

- `index.html`, `src/`: the page. It shows one scene at a time (Evening, Match, Fleet, Drivers, Borders, Proof), and the address says which, for example `#drivers/move`. Detail waits in side sheets (`<dialog>`).
  - `src/scenes.js`: moving between scenes, the sheets, the matching game, the fleet slider, the guess and the ten predictions.
  - `src/main.js`: the evening, the missed-ride graphs and the ten added cars. `src/lessons.js`: the other figures. `src/island.js`: the map.
  - `src/content.js`: words and numbers for the Proof scene and its sheets.
- `city.html`, `src/city/`: the 3D map from `../experience`, copied here and restyled by `src/city/skin.css`. The original is unchanged.
- `data/`: packed results copied from `../experience/data`, built by `../experience/tools/build_data.py`.
- `data/moves.js`: results of the 118-evening study, built by `python3 site/tools/moves.py` from `../reports/gates/data`, `data7000`, `data5000` and `../reports/robust`. It holds every result at 5,000, 7,000 and 10,000 cars side by side. `data/gates.js` holds recorded flows and driver pay.
- `python3 tools/check.py`: compares the printed numbers with the study files and recomputes the 118-evening results from the raw replays. Run it after editing any number.

Design rules: each scene fits one screen, says one thing and gives one thing to do. Blue is one app, red is the other, and together they print black. Solid means someone got a ride. A ring means they did not.
