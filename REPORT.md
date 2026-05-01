# Report (Template) — Dynamic Wumpus Logic Agent

## Links (fill these in)

- GitHub: <PASTE_LINK>
- Live deployment (Vercel): <PASTE_LINK>
- LinkedIn demo post: <PASTE_LINK>

## Problem Summary

Build a web-based Wumpus World agent that navigates a dynamic grid, receives percepts (breeze/stench), maintains a propositional logic knowledge base, and uses automated **Resolution Refutation** to determine whether adjacent cells are safe.

## Environment Model

- Grid size is dynamic: Rows × Cols.
- Hazards:
  - Pits are placed randomly with probability `p`.
  - Exactly one Wumpus is placed randomly.
  - The agent does not know hazard locations.
- Percepts at a cell `(r,c)`:
  - `Breeze(r,c)` is true iff at least one adjacent cell contains a pit.
  - `Stench(r,c)` is true iff at least one adjacent cell contains the Wumpus.

## Knowledge Representation

Propositional symbols:

- `P_r_c`: pit in cell `(r,c)`
- `W_r_c`: wumpus in cell `(r,c)`
- `B_r_c`: breeze perceived in `(r,c)`
- `S_r_c`: stench perceived in `(r,c)`

For each cell `(r,c)`, the KB contains these environment rules:

- `B_r_c ↔ (P_adj1 ∨ P_adj2 ∨ ...)`
- `S_r_c ↔ (W_adj1 ∨ W_adj2 ∨ ...)`
- `¬P_r_c ∨ ¬W_r_c` (a cell cannot contain both)

When the agent visits a cell `(r,c)` and survives, it TELLs:

- `¬P_r_c`
- `¬W_r_c`

When the agent perceives percepts in `(r,c)`, it TELLs:

- `B_r_c` or `¬B_r_c`
- `S_r_c` or `¬S_r_c`

## CNF Conversion

The Python logic engine performs CNF conversion in these steps:

1. Eliminate `→` and `↔`.
2. Push negations inward to get Negation Normal Form (NNF).
3. Distribute `∨` over `∧` to obtain CNF.
4. Extract CNF clauses as a list of disjunction-clauses.

## Resolution Refutation (ASK)

To determine if the KB entails a query literal `q`:

- Check if `KB ∧ ¬q` is **unsatisfiable** using resolution.
- If unsatisfiable, then `KB ⊨ q`.

The implementation uses Set-of-Support resolution:

- Start with all KB clauses.
- Add support clauses from `¬q`.
- Repeatedly resolve support clauses against clauses containing complementary literals.
- If the empty clause `□` is derived, a contradiction is found → entailment proved.

## Agent Policy

- Before moving into an unvisited adjacent cell, the agent asks the KB if the cell is safe:
  - `KB ⊨ ¬P_r_c` and `KB ⊨ ¬W_r_c`
- The agent only moves into provably safe cells.
- If no provably safe move exists, it stops with status `stuck`.

## Metrics

The UI displays:

- Total number of resolution inference steps (sum of resolution steps across ASK queries)
- Current percepts at the agent location

## Implementation Notes

- Python engine: `public/wumpus_logic.py` (runs in-browser with Pyodide)
- UI: Vite + Vanilla JS (`src/main.js`, `src/style.css`)
