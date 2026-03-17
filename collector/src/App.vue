<template>
  <div class="shell">
    <header class="header glass">
      <div class="brand">
        <div class="logo" aria-hidden="true"></div>
        <div>
          <h1 class="title">Lead Collector</h1>
          <p class="subtitle">User-facing app: submit leads & record real data</p>
        </div>
      </div>
      <div class="status">
        <span class="dot" :class="apiOnline ? 'on' : 'off'"></span>
        {{ apiOnline ? 'API Online' : 'API Offline' }}
      </div>
    </header>

    <nav class="nav">
      <button class="tab" :class="{active: tab==='new'}" @click="tab='new'">New submission</button>
      <button class="tab" :class="{active: tab==='history'}" @click="tab='history'">History</button>
    </nav>

    <main v-if="tab==='new'" class="grid">
      <section class="card glass">
        <h2>Submit a lead</h2>
        <p class="hint">This will predict and store the submission in the backend database.</p>

        <div class="form">
          <div class="field">
            <label>Lead Name</label>
            <input v-model="form.lead_name" placeholder="e.g. Nguyen Van A" />
          </div>

          <div class="field">
            <label>Total Visits</label>
            <input type="number" v-model.number="form.TotalVisits" min="0" />
          </div>

          <div class="field">
            <label>Time on Website (s)</label>
            <input type="number" v-model.number="form.TotalTimeSpentOnWebsite" min="0" />
          </div>

          <div class="field">
            <label>Page Views / Visit</label>
            <input type="number" v-model.number="form.PageViewsPerVisit" min="0" step="0.1" />
          </div>

          <div class="field">
            <label>Activity Score</label>
            <input type="number" v-model.number="form.AsymmetriqueActivityScore" min="0" max="20" />
          </div>

          <div class="field">
            <label>Profile Score</label>
            <input type="number" v-model.number="form.AsymmetriqueProfileScore" min="0" max="20" />
          </div>

          <div class="field">
            <label>Lead Source</label>
            <select v-model="form.LeadSource">
              <option v-for="s in leadSources" :key="s" :value="s">{{ s }}</option>
            </select>
          </div>

          <div class="field">
            <label>Lead Origin</label>
            <select v-model="form.LeadOrigin">
              <option v-for="s in leadOrigins" :key="s" :value="s">{{ s }}</option>
            </select>
          </div>

          <div class="field">
            <label>Occupation</label>
            <select v-model="form.Occupation">
              <option v-for="s in occupations" :key="s" :value="s">{{ s }}</option>
            </select>
          </div>

          <div class="field">
            <label>City</label>
            <select v-model="form.City">
              <option v-for="s in cities" :key="s" :value="s">{{ s }}</option>
            </select>
          </div>

          <div class="field">
            <label>Lead Quality</label>
            <select v-model="form.LeadQuality">
              <option v-for="s in leadQualities" :key="s" :value="s">{{ s }}</option>
            </select>
          </div>

          <div class="field">
            <label>Last Activity</label>
            <select v-model="form.LastActivity">
              <option v-for="s in lastActivities" :key="s" :value="s">{{ s }}</option>
            </select>
          </div>
        </div>

        <div class="actions">
          <button class="btn primary" :disabled="saving || !apiOnline" @click="submit">
            {{ saving ? 'Saving…' : 'Submit & record' }}
          </button>
          <button class="btn ghost" :disabled="saving" @click="reset">Reset</button>
        </div>

        <div v-if="error" class="error">⚠ {{ error }}</div>
        <div v-else-if="lastSaved" class="ok">
          ✓ Saved as #{{ lastSaved.id }} — Score {{ lastSaved.score }} ({{ (lastSaved.probability*100).toFixed(1) }}%)
        </div>
      </section>

      <section class="card glass">
        <h2>Recent saved leads</h2>
        <p class="hint">Latest submissions stored in DB.</p>

        <table class="table" v-if="history.length">
          <thead>
            <tr>
              <th>ID</th>
              <th>Lead</th>
              <th>Score</th>
              <th>Tier</th>
              <th>Created</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in history" :key="r.id">
              <td><strong>#{{ r.id }}</strong></td>
              <td>{{ r.lead_name }}</td>
              <td>{{ r.score }}</td>
              <td><span class="pill" :class="r.tier.toLowerCase()">{{ r.tier }}</span></td>
              <td>{{ new Date(r.created_at).toLocaleString() }}</td>
            </tr>
          </tbody>
        </table>
        <div v-else class="hint">No saved leads yet.</div>
      </section>
    </main>

    <main v-else class="card glass">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:12px;">
        <div>
          <h2 style="margin:0 0 6px">History</h2>
          <p class="hint" style="margin:0">All saved leads (latest first).</p>
        </div>
        <button class="btn ghost" :disabled="loading" @click="loadHistory">
          {{ loading ? 'Loading…' : 'Refresh' }}
        </button>
      </div>

      <div v-if="loadErr" class="error">⚠ {{ loadErr }}</div>

      <table class="table" v-if="history.length">
        <thead>
          <tr>
            <th>ID</th>
            <th>Lead</th>
            <th>Score</th>
            <th>Tier</th>
            <th>Probability</th>
            <th>Created</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in history" :key="r.id">
            <td><strong>#{{ r.id }}</strong></td>
            <td>{{ r.lead_name }}</td>
            <td>{{ r.score }}</td>
            <td><span class="pill" :class="r.tier.toLowerCase()">{{ r.tier }}</span></td>
            <td>{{ (r.probability*100).toFixed(1) }}%</td>
            <td>{{ new Date(r.created_at).toLocaleString() }}</td>
          </tr>
        </tbody>
      </table>
      <div v-else class="hint" style="padding-top:12px;">No saved leads yet.</div>
    </main>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { api } from './api.js'

const tab = ref('new')
const apiOnline = ref(false)

const leadSources   = ['Google','Organic Search','Direct Traffic','Referral Sites','Olark Chat','Facebook','Email']
const leadOrigins   = ['Landing Page Submission','API','Lead Add Form']
const occupations   = ['Unemployed','Working Professional','Student','Businessman','Housewife']
const cities        = ['Mumbai','Thane & Outskirts','Other Cities','Other Metro Cities','Select','Other Cities of Maharashtra']
const leadQualities = ['High in Relevance','Might be','Not Sure','Low in Relevance','Worst']
const lastActivities= ['Email Opened','Page Visited on Website','Email Link Clicked','Form Submitted on Website','Had a Phone Conversation','Converted to Lead','Olark Chat Conversation','Unreachable','Email Bounced']

const defaultForm = () => ({
  lead_name: '',
  TotalVisits: 4,
  TotalTimeSpentOnWebsite: 800,
  PageViewsPerVisit: 3,
  AsymmetriqueActivityScore: 15,
  AsymmetriqueProfileScore: 16,
  LeadSource: 'Google',
  LeadOrigin: 'Landing Page Submission',
  Occupation: 'Unemployed',
  City: 'Mumbai',
  LeadQuality: 'Might be',
  LastActivity: 'Email Opened',
})

const form = ref(defaultForm())
const saving = ref(false)
const error = ref('')
const lastSaved = ref(null)

const history = ref([])
const loading = ref(false)
const loadErr = ref('')

function buildBody() {
  return {
    lead_name: form.value.lead_name || 'Anonymous',
    features: {
      TotalVisits:                    form.value.TotalVisits,
      'Total Time Spent on Website':  form.value.TotalTimeSpentOnWebsite,
      'Page Views Per Visit':         form.value.PageViewsPerVisit,
      'Asymmetrique Activity Score':  form.value.AsymmetriqueActivityScore,
      'Asymmetrique Profile Score':   form.value.AsymmetriqueProfileScore,
      'Lead Source':                  form.value.LeadSource,
      'Lead Origin':                  form.value.LeadOrigin,
      'What is your current occupation': form.value.Occupation,
      City:                           form.value.City,
      'Lead Quality':                 form.value.LeadQuality,
      'Last Activity':                form.value.LastActivity,
      'Do Not Email':                 'No',
      'Do Not Call':                  'No',
    },
  }
}

async function loadHistory() {
  loading.value = true
  loadErr.value = ''
  try {
    const rows = await api.listLeads(100)
    history.value = rows.sort((a, b) => b.id - a.id)
  } catch (e) {
    loadErr.value = e?.message || 'Failed to load history'
  } finally {
    loading.value = false
  }
}

async function submit() {
  saving.value = true
  error.value = ''
  lastSaved.value = null
  try {
    lastSaved.value = await api.createLead(buildBody())
    await loadHistory()
  } catch (e) {
    error.value = e?.message || 'Submit failed'
  } finally {
    saving.value = false
  }
}

function reset() {
  form.value = defaultForm()
  error.value = ''
  lastSaved.value = null
}

onMounted(async () => {
  try {
    await api.health()
    apiOnline.value = true
    await loadHistory()
  } catch (e) {
    apiOnline.value = false
  }
})
</script>

