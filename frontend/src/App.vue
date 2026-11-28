<script setup>
import { ref, watch, onMounted, onUnmounted } from 'vue'

const API_BASE = 'http://127.0.0.1:5000/api'

const events = ref([])
const faults = ref({ fault_events: [], faulty_lots: [], skipped_stations: [] })
const traceResult = ref(null)

const lotFilter = ref('')
const productFilter = ref('')
const traceProductId = ref('PRD-0003')
const loading = ref(false)
const errorMsg = ref('')

const autoRefresh = ref(true)
let pollTimer = null

async function loadAll() {
  loading.value = true
  errorMsg.value = ''
  try {
    const params = new URLSearchParams()
    if (lotFilter.value.trim()) params.set('lot_id', lotFilter.value.trim())
    if (productFilter.value.trim()) params.set('product_id', productFilter.value.trim())

    const [eventsRes, faultsRes] = await Promise.all([
      fetch(`${API_BASE}/events?${params.toString()}`),
      fetch(`${API_BASE}/faults`),
    ])

    if (!eventsRes.ok || !faultsRes.ok) {
      throw new Error('Nem sikerült elérni a Flask API-t.')
    }

    events.value = await eventsRes.json()
    faults.value = await faultsRes.json()
  } catch (err) {
    errorMsg.value = err.message || 'Hiba történt az adatok betöltésekor.'
  } finally {
    loading.value = false
  }
}

async function searchTrace() {
  const pid = traceProductId.value.trim()
  if (!pid) return
  errorMsg.value = ''
  try {
    const res = await fetch(`${API_BASE}/trace/${encodeURIComponent(pid)}`)
    if (!res.ok) throw new Error('Hiba a darab lekérdezésekor.')
    traceResult.value = await res.json()
  } catch (err) {
    errorMsg.value = err.message
  }
}

function startPolling() {
  stopPolling()
  pollTimer = setInterval(() => {
    loadAll()
    if (traceProductId.value.trim()) {
      searchTrace()
    }
  }, 3000)
}

function stopPolling() {
  if (pollTimer !== null) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

watch(autoRefresh, (enabled) => {
  if (enabled) {
    startPolling()
  } else {
    stopPolling()
  }
})

onMounted(() => {
  loadAll()
  searchTrace()
  if (autoRefresh.value) {
    startPolling()
  }
})

onUnmounted(() => {
  stopPolling()
})
</script>

<template>
  <div class="container">
    <h1>Traceability Dashboard</h1>

    <p v-if="errorMsg" class="error">{{ errorMsg }}</p>

    <div class="top-group">
      <div class="card faults-card">
        <h2>Hibák és hiányzó állomások</h2>

        <div class="faults-scroll">
          <div class="lot-refresh-row">
            <p class="lot-text">
              <strong>Hibás sarzsok (LOT):</strong>
              <span v-if="faults.faulty_lots.length"> {{ faults.faulty_lots.join(', ') }}</span>
              <span v-else> Nincs</span>
            </p>
          </div>

          <h3>Kihagyott állomások</h3>
          <ul v-if="faults.skipped_stations.length" class="fault-list">
            <li v-for="item in faults.skipped_stations" :key="item.product_id">
              <strong>{{ item.product_id }}</strong> ({{ item.lot_id }}) — hiányzik:
              {{ item.missing_stations.join(', ') }}
            </li>
          </ul>
          <p v-else>Nincs kihagyott állomás.</p>

          <h3>FAIL események ({{ faults.fault_events.length }})</h3>
          <ul v-if="faults.fault_events.length" class="fault-list">
            <li v-for="f in faults.fault_events" :key="f.id">
              {{ f.product_id }} | {{ f.lot_id }} | {{ f.station }} | <strong>{{ f.status }}</strong>
            </li>
          </ul>
          <p v-else>Nincs FAIL státuszú esemény.</p>
        </div>
      </div>

      <div class="card">
        <h2>Eseménynapló</h2>
        <div class="row">
          <input v-model="lotFilter" placeholder="Szűrés lot_id alapján" />
          <input v-model="productFilter" placeholder="Szűrés product_id alapján" />
          <button @click="loadAll">{{ loading ? 'Frissítés...' : 'Frissítés' }}</button>
        </div>

        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Product</th>
                <th>Lot</th>
                <th>Station</th>
                <th>Status</th>
                <th>Timestamp</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="ev in events" :key="ev.id">
                <td>{{ ev.id }}</td>
                <td>{{ ev.product_id }}</td>
                <td>{{ ev.lot_id }}</td>
                <td>{{ ev.station }}</td>
                <td>{{ ev.status }}</td>
                <td>{{ ev.timestamp }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="card bottom-card">
      <h2>Darab nyomon követése (Trace)</h2>
      <div class="row">
        <input v-model="traceProductId" placeholder="pl. PRD-0003" @keyup.enter="searchTrace" />
        <button @click="searchTrace">Keresés</button>
      </div>

      <div v-if="traceResult">
        <p>
          <strong>{{ traceResult.product_id }}</strong> —
          <span v-if="traceResult.has_missing_station" class="warn">
            Hiányzó állomás: {{ traceResult.missing_stations.join(', ') }}
          </span>
          <span v-else class="ok">Minden állomáson megjelent</span>
        </p>
        <ul>
          <li v-for="ev in traceResult.events" :key="ev.id">
            {{ ev.station }} — {{ ev.status }} ({{ ev.timestamp }})
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>

<style scoped>
.container {
  max-width: 1400px;
  margin: 0 auto;
  padding: 28px;
  font-family: system-ui, sans-serif;
}
h1 {
  margin-bottom: 20px;
}
h2 {
  margin-top: 0;
  margin-bottom: 16px;
}
h3 {
  margin-top: 20px;
  margin-bottom: 10px;
}
.faults-scroll {
  max-height: 455px;
  overflow-y: auto;
  padding-right: 6px;
}
.top-group {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.8fr);
  gap: 20px;
  align-items: stretch;
  margin-bottom: 20px;
}
@media (max-width: 1000px) {
  .top-group {
    grid-template-columns: 1fr;
  }
}
.card {
  border: 1px solid #444;
  border-radius: 8px;
  padding: 20px;
  box-sizing: border-box;
}
.faults-card {
  display: flex;
  flex-direction: column;
}
.lot-refresh-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}
.lot-text {
  margin: 0;
  line-height: 1.5;
}
.fault-list {
  padding-left: 20px;
  margin-top: 8px;
  margin-bottom: 16px;
}
.fault-list li {
  margin-bottom: 10px;
  line-height: 1.45;
}
.row {
  display: flex;
  gap: 10px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}
input {
  padding: 8px 12px;
  min-width: 0;
  flex: 1;
  background: #18181b;
  color: #f4f4f5;
  border: 1px solid #52525b;
  border-radius: 6px;
  font-size: 0.9rem;
  outline: none;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}
input::placeholder {
  color: #a1a1aa;
}
input:focus {
  border-color: #60a5fa;
  box-shadow: 0 0 0 2px rgba(96, 165, 250, 0.25);
}
button {
  padding: 8px 14px;
  background: #27272a;
  color: #f4f4f5;
  border: 1px solid #52525b;
  border-radius: 6px;
  font-size: 0.9rem;
  font-weight: 500;
  cursor: pointer;
  transition: background-color 0.15s ease, border-color 0.15s ease;
}
button:hover {
  background: #3f3f46;
  border-color: #71717a;
}
button:active {
  background: #18181b;
}
.btn-active {
  background: #14532d;
  border-color: #22c55e;
  color: #dcfce7;
}
.btn-active:hover {
  background: #166534;
}
.table-wrap {
  overflow-x: auto;
  max-height: 400px;
  overflow-y: auto;
}
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
}
th,
td {
  border-bottom: 1px solid #333;
  padding: 8px 10px;
  text-align: left;
  white-space: nowrap;
}
.error,
.warn {
  color: #f87171;
}
.ok {
  color: #4ade80;
}
</style>