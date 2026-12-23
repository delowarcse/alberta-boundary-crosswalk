# FAQ

**Which weights should I use?**
Population weights for anything people carry with them (counts of people, cases, clients, households). Area weights only for things spread over land. When unsure, compute both and report how different they are; the app shows this.

**Why do my weights not add to 1?**
They always do for every unit that overlaps anything; `crosswalk qa` checks it. If a unit is missing from the crosswalk entirely, it overlaps nothing on the other side and is listed under unmatched units.

**Why was part of my unit dropped?**
Either it was a sliver (under 0.1% of both units, usually from two boundaries that should coincide but were digitized differently) or it overlaps no target unit. The quality report gives the area and people involved. Change `options.sliver_share` to keep smaller pieces.

**Can I use it outside Alberta?**
Yes. Pass `--crs` with a projected CRS for your region and your own boundary and population files. Only `crosswalk fetch` and the published crosswalks are Alberta-specific.

**Can I move rates, such as a per cent or a rate per 1,000?**
Yes, with `--kind rate`. Rates are averaged using target-side shares, not split and added.

**Why do FSA results never get below about 2% error?**
Statistics Canada's published FSA counts differ from the sum of the dissemination areas inside the FSA boundaries by 1.95%. See [Results](results.md#reading-these-numbers).

**Does anything leave my machine?**
Only `crosswalk fetch` downloads data. Building, checking, interpolating and the app run offline; maps load background tiles from OpenStreetMap in your browser.

**Why are there no health zones?**
Health geographies are deliberately out of scope. The tool works with any boundaries you supply.
