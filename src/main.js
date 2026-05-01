import './style.css'

const PYODIDE_INDEX_URL = 'https://cdn.jsdelivr.net/pyodide/v0.26.1/full/'

function clampInt(value, min, max) {
  const n = Number.parseInt(String(value), 10)
  if (Number.isNaN(n)) {
    return min
  }
  return Math.max(min, Math.min(max, n))
}

function formatPercepts(percepts) {
  const active = []
  if (percepts.breeze) active.push('Breeze')
  if (percepts.stench) active.push('Stench')
  return active.length === 0 ? 'None' : active.join(', ')
}

const DEFAULT_ROWS = 4
const DEFAULT_COLS = 4
const PIT_PROBABILITY = 0.2

const app = document.querySelector('#app')

app.innerHTML = `
  <div class="appShell">
    <header class="topbar">
      <div class="titleBlock">
        <h1>Dynamic Wumpus Logic Agent</h1>
        <p class="subtitle">Knowledge-Based Agent using Propositional Logic + Resolution Refutation</p>
      </div>

      <div class="controls">
        <label>
          <span>Rows</span>
          <input id="rows" type="number" min="2" max="10" value="${DEFAULT_ROWS}" />
        </label>
        <label>
          <span>Cols</span>
          <input id="cols" type="number" min="2" max="10" value="${DEFAULT_COLS}" />
        </label>
        <button id="newEpisode" type="button">New Episode</button>
        <button id="step" type="button" disabled>Step</button>
      </div>
    </header>

    <main class="layout">
      <section class="gridPanel">
        <div id="grid" class="grid" aria-label="Wumpus grid"></div>
        <div class="legend" aria-label="Legend">
          <div class="legendItem"><span class="swatch unknown"></span><span>Unknown</span></div>
          <div class="legendItem"><span class="swatch safe"></span><span>Safe</span></div>
          <div class="legendItem"><span class="swatch hazard"></span><span>Hazard</span></div>
          <div class="legendItem"><span class="swatch agent"></span><span>Agent</span></div>
        </div>
      </section>

      <aside class="dashboard">
        <h2>Metrics</h2>
        <div class="metric"><span>Inference steps</span><span id="inferenceSteps">0</span></div>
        <div class="metric"><span>Current percepts</span><span id="percepts">—</span></div>
        <div class="metric"><span>Status</span><span id="status">Ready</span></div>
      </aside>
    </main>
  </div>
`

const rowsInput = /** @type {HTMLInputElement} */ (document.querySelector('#rows'))
const colsInput = /** @type {HTMLInputElement} */ (document.querySelector('#cols'))
const newEpisodeBtn = /** @type {HTMLButtonElement} */ (document.querySelector('#newEpisode'))
const stepBtn = /** @type {HTMLButtonElement} */ (document.querySelector('#step'))
const gridEl = /** @type {HTMLDivElement} */ (document.querySelector('#grid'))
const inferenceEl = /** @type {HTMLSpanElement} */ (document.querySelector('#inferenceSteps'))
const perceptsEl = /** @type {HTMLSpanElement} */ (document.querySelector('#percepts'))
const statusEl = /** @type {HTMLSpanElement} */ (document.querySelector('#status'))

/** @type {any} */
let pyodide = null
/** @type {any} */
let createEpisode = null

/** @type {any} */
let episode = null

/** @type {any|null} */
let lastState = null

function render() {
  if (!lastState) {
    gridEl.innerHTML = ''
    inferenceEl.textContent = '0'
    perceptsEl.textContent = '—'
    statusEl.textContent = createEpisode ? 'Ready' : 'Loading Python…'
    return
  }

  const state = lastState
  gridEl.style.setProperty('--cols', String(state.cols))
  gridEl.style.setProperty('--rows', String(state.rows))
  gridEl.innerHTML = ''

  let idx = 0
  for (let r = 1; r <= state.rows; r += 1) {
    for (let c = 1; c <= state.cols; c += 1) {
      const cell = document.createElement('div')
      const cellState = state.grid[idx]
      idx += 1
      cell.className = `cell ${cellState}`
      cell.title = `(${r}, ${c})`
      if (cellState === 'agent') {
        cell.textContent = 'A'
      }
      gridEl.append(cell)
    }
  }

  inferenceEl.textContent = String(state.inferenceSteps)
  perceptsEl.textContent = formatPercepts(state.percepts)
  statusEl.textContent = state.status
}

function setStateFromPython() {
  if (!episode) {
    lastState = null
    render()
    return
  }
  const json = episode.state_json()
  lastState = JSON.parse(json)
  render()

  if (lastState.status !== 'alive') {
    stepBtn.disabled = true
  }
}

function startNewEpisode() {
  if (!createEpisode) {
    return
  }
  const rows = clampInt(rowsInput.value, 2, 10)
  const cols = clampInt(colsInput.value, 2, 10)
  rowsInput.value = String(rows)
  colsInput.value = String(cols)

  if (episode && typeof episode.destroy === 'function') {
    episode.destroy()
  }

  episode = createEpisode(rows, cols, PIT_PROBABILITY)
  stepBtn.disabled = false
  setStateFromPython()
}

newEpisodeBtn.addEventListener('click', startNewEpisode)
stepBtn.addEventListener('click', () => {
  if (!episode) return
  episode.step()
  setStateFromPython()
})

async function initPython() {
  try {
    newEpisodeBtn.disabled = true
    stepBtn.disabled = true
    statusEl.textContent = 'Loading Python…'

    // loadPyodide comes from index.html (CDN script)
    // eslint-disable-next-line no-undef
    pyodide = await loadPyodide({ indexURL: PYODIDE_INDEX_URL })

    const pyCode = await fetch('/wumpus_logic.py').then((r) => r.text())
    pyodide.runPython(pyCode)
    createEpisode = pyodide.globals.get('create_episode')

    newEpisodeBtn.disabled = false
    startNewEpisode()
  } catch (err) {
    console.error(err)
    statusEl.textContent = 'Python init failed'
  }
}

render()
initPython()
