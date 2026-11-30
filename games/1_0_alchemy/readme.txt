# Alchemy Cascade (1_0_alchemy)

7x7 cluster-pays tumble game, derived from 0_0_cluster, with one added mechanic.

#### Catalyst (symbol "C", special attribute "catalyst")
Evaluated every time the board is about to be scored: after the initial reveal and after every tumble.
Each Catalyst, in reading order (reel by reel, top to bottom):
  1. looks at its plain neighbours (not wild, scatter or another catalyst),
  2. picks the most common symbol among them (ties go to the higher-paying symbol, see config.symbol_rank),
  3. converts every other plain neighbour to that symbol and turns itself into that symbol.
A Catalyst with no plain neighbour stays on the board, dormant, until it has one.
Later Catalysts see the conversions made by earlier ones, so the frontend must play the `catalysts`
array of a `transmute` event in order.

#### Philosopher's Stone mode (free game)
In the free game the reach grows from the 4 orthogonal neighbours (radius 1) to all 8 surrounding cells
(radius 2). Free-game position multipliers from the cluster sample still apply.

#### Events
`transmute` { radius, catalysts: [ { reel, row, symbol, converted: [ { reel, row, from, to } ] } ] }
Emitted before `winInfo`, only when something changed. Rows include the +1 top-padding offset, like winInfo.

#### Status
Math runs and emits valid books. NOT balanced: Catalyst density in reels/*.csv (about 2% base, 3.5% free)
makes the game far too generous. Needs lower density and/or a lower paytable, then the optimizer (needs Rust).
Frontend handler for `transmute` is not written.
