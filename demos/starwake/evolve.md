# Starwake league lab

Run these commands from the repository root with Bun. The search runs offline and changes no files unless you pass `--write`.

```sh
bun demos/starwake/evolve.ts --quick
bun demos/starwake/evolve.ts --check
bun demos/starwake/evolve.ts --seed 20261212 --write
bun demos/starwake/evolve.ts --json
bun test ./demos/starwake/evolve.test.ts
```

The quick run samples 192 candidates. The full run evolves 12 populations of 64 new courses over 32 generations. The default seed is 20261212. Use `--check` to repeat the full search and compare every byte of `source/LeagueData.mc`. JSON includes the routes, fitness scores, tune sweep, exploit results and the alternative leader pace for each winner.

## What the search rewards

Each population starts with a different map outline and required pieces. Each round keeps the top quarter, crosses two parents at a random point, mutates a piece and moves a vertex. Fresh layouts enter with 12% probability. The search rejects duplicate routes and crowded vertices. The first three families avoid tubes and loops.

Each candidate faces the same three steering-error seeds and tunes of -5, 0 and +5. Rookies steer every 440 ms and sometimes miss a pad cue. Club drivers steer every 280 ms. Aces steer every 160 ms, chase drafts and countersteer slides. Each drives against five moving rivals. A paired ace takes the left forks. Another club driver holds right until the one-third boost unlock, then tries to recover. A final driver stays centred and requests boost every step.

The score rewards finishes, ace wins, clean speed, passing, recoveries and varied pieces. It targets a 6% to 14% rookie time deficit, speed variation near 36 m/s and a right fork worth about 2.5% across the race. It penalizes repeated pieces, excessive impacts and courses where a stationary steering target is competitive. The 16 finalists race on 12 fresh trials per policy and face boost spam at every tune. The selected winner gets 30 further trials per driving policy. Par starts near the rookie mean and approaches the ace mean. The final ordering combines rookie time, impacts, mastery gap and the margin between club time and par.

| Column | Measurement |
| --- | --- |
| flow | Fraction of post-launch time at 245 m/s or faster without damage |
| SD | Mean within-race speed standard deviation in m/s after the first two seconds |
| pass | Mean positions gained, including retakes |
| gap | Mean rookie time above the ace time, relative to the ace time |
| rally | Win rate after a forced poor start outside the top three, counting early wrecks as losses |
| cut, hits | Left minus right time relative to right time, and extra impacts on the right |
| win | Ace wins against stock traffic |
| tune | Lowest mean club time across 12 trials per tune |

For scoring, a wreck counts as driving the course at 200 m/s. The separate tune audit charges 120 seconds per wreck. Distance counts actual motion up to the finish or wreck, excluding the extra progress credited on shortcuts.

## Limits

The 40 ms model uses floating-point arithmetic and noisily aimed controls. It models turn pull, tube wrapping, pitch, neutral jump trim, drift and regrip, rail drain, repair dwell, contact, drafting and pads. The right fork saves 18% of the channel between the two 128 m approaches. Fork pads give boost. Tunnels and rolls affect length and geometry, with no visibility penalty. The model omits combat, variable frame timing, touch latency and human perception. Use the results to compare simulated policies. Human win rates and watch performance remain unmeasured.

The league assumes a fixed 356 m/s normal boost and applies the tune bonus to cruise. The alternate sweep applies it to both. The leader experiment retains the grid lead and launch surge, then solves for the pace that reaches the finish at par. It reruns traffic with that leader, so contact and drafting can change.

## Default league results

Seed 20261212 evaluated 24,576 courses over 415,380 simulated starts. The drivers covered 3,366,827 km. The 40,785 wrecks include deliberate rail and recovery tests. The same seed reproduces the complete league table.

- Keep normal boost at 356 m/s for every tune. Giving +7 a higher boost speed saved 1,209 ms on average in the club sweep. With fixed boost, −2 beat neutral by only 27 ms, less than one simulation step.
- Pace the leader to par. Centre steering with repeated boosts won 117 of 180 starts against the stock pack despite missing every par. Against the adjusted leader it won zero. Rookies won 6 of 180, club drivers won 117 and aces won 180.
- The leader's base speed in m/s is `(metres - 151 - 54 * min(15, moving)) / moving`, where `moving = parMs / 1000 - 0.6`. This keeps the launch surge intact. The JSON report gives each result under `parLeader`.

A second test drives the compiled release game with 40 ms steps. Run `bun demos/starwake/playtest.ts` after building. The drivers steer by holding a finger still, as a player does. The driver that steers for pads, countersteers and takes shortcuts sets its hold every 160 ms and won 12 of 12 courses at neutral tune. A second driver follows the same line through the game's touch handler, every 280 ms, with 10 pixels of random error in where the finger lands. It won 10 of 12 and came second in the other two. The two drivers that stayed centred and repeatedly requested boost won none, even with the accelerator engaged. These are scripted runs without input latency.
