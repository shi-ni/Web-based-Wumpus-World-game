# Dynamic Wumpus Logic Agent (Web App)

A web-based Wumpus World agent that **receives percepts dynamically** as it moves and uses a **Propositional Logic Knowledge Base** with **Resolution Refutation** to deduce safe cells.

## Key Features

- **Dynamic grid sizing** (Rows × Cols)
- **Random hazards per episode** (Pits + one Wumpus) — unknown to the agent
- **Percepts**: Breeze (adjacent to pit), Stench (adjacent to wumpus)
- **Knowledge-Based Agent**:
  - `TELL` percept rules into a propositional KB
  - `ASK` safety via **automated resolution refutation**
- **Visualization (required colors)**:
  - Safe cells = green
  - Unknown/unvisited = gray
  - Confirmed hazards (pit/wumpus) = red
- **Metrics dashboard**: total resolution inference steps + current percepts

## Where the Python Logic Lives

The inference engine is implemented in Python and runs in the browser via **Pyodide**:

- `src/logic/wumpus_logic.py` — CNF conversion, resolution refutation, KB, world, and agent

The JavaScript code is UI + rendering only:

- `src/main.js` — loads Pyodide, calls the Python agent, renders the grid

## Run Locally

Requirements: Node.js 18+ (works with newer versions too)

```bash
npm install
npm run dev
```

Then open the URL printed in the terminal (usually `http://localhost:5173/`).

## Deploy to Vercel

1. Push this repository to GitHub.
2. In Vercel: **New Project → Import Git Repository**.
3. Framework preset: **Vite** (auto-detected)
4. Build command: `npm run build`
5. Output directory: `dist`

## Notes

- The agent only moves into cells it can prove safe using resolution. If no provably safe move exists, it stops with status `stuck`.
