<template>
  <div class="app-shell">
    <!-- ── Animated background ───────────────────────────── -->
    <div class="bg-grid" aria-hidden="true" />
    <div class="bg-orb orb-1" aria-hidden="true" />
    <div class="bg-orb orb-2" aria-hidden="true" />
    <div class="bg-orb orb-3" aria-hidden="true" />

    <!-- ── Header ────────────────────────────────────────── -->
    <header class="app-header glass fade-up">
      <div class="header-brand">
        <div class="brand-icon">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
            <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </div>
        <div>
          <h1 class="brand-name">LeadScore <span class="brand-ai">AI</span></h1>
          <p class="brand-tag">Intelligent Lead Conversion Prediction</p>
        </div>
      </div>

      <div class="header-stats" v-if="modelInfo">
        <div class="stat-chip">
          <span class="stat-label">AUC</span>
          <span class="stat-value">{{ modelInfo.metrics.auc }}</span>
        </div>
        <div class="stat-chip">
          <span class="stat-label">Accuracy</span>
          <span class="stat-value">{{ (modelInfo.metrics.accuracy*100).toFixed(1) }}%</span>
        </div>
        <div class="stat-chip">
          <span class="stat-label">Model</span>
          <span class="stat-value">{{ modelInfo.model_type }}</span>
        </div>
        <div class="status-dot" :class="apiOnline ? 'online':'offline'" :title="apiOnline?'API Online':'API Offline'"/>
      </div>
    </header>

    <!-- ── Nav tabs ───────────────────────────────────────── -->
    <nav class="app-nav fade-up" style="animation-delay:.1s">
      <button v-for="tab in tabs" :key="tab.id"
        class="nav-tab" :class="{active: activeTab===tab.id}"
        @click="activeTab=tab.id">
        <span class="nav-icon" v-html="tab.icon" />
        {{ tab.label }}
      </button>
    </nav>

    <!-- ══════════════════════════════════════════════════════
         TAB: DASHBOARD
    ══════════════════════════════════════════════════════════ -->
    <main v-if="activeTab==='dashboard'" class="tab-content fade-up" style="animation-delay:.15s">

      <!-- KPI row -->
      <div class="kpi-row">
        <div class="kpi-card glass" v-for="(kpi,i) in kpis" :key="i">
          <div class="kpi-icon" :style="`background:${kpi.bg}`" v-html="kpi.icon" />
          <div>
            <div class="kpi-value">{{ kpi.value }}</div>
            <div class="kpi-label">{{ kpi.label }}</div>
          </div>
        </div>
      </div>

      <!-- Demo leads table + score distribution chart -->
      <div class="dashboard-grid">
        <!-- table -->
        <div class="glass table-card">
          <div class="card-header">
            <h2 class="card-title">Live Lead Dashboard</h2>
            <button class="btn btn-ghost btn-sm" @click="loadDemoLeads" :disabled="demoLoading">
              <span v-if="demoLoading" class="spin-icon">⟳</span>
              <span v-else>↺</span>
              Refresh
            </button>
          </div>

          <div v-if="demoLoading" class="skeleton-rows">
            <div class="skeleton-row" v-for="n in 8" :key="n" />
          </div>

          <div v-else-if="demoLeads.length" class="leads-table-wrap">
            <table class="leads-table">
              <thead>
                <tr>
                  <th>Lead</th>
                  <th>Score</th>
                  <th>Tier</th>
                  <th>Probability</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="lead in sortedDemoLeads" :key="lead.lead_name"
                  class="lead-row" @click="selectLead(lead)">
                  <td>
                    <div class="lead-name-cell">
                      <div class="avatar" :style="`background:${avatarColor(lead.lead_name)}`">
                        {{ lead.lead_name?.charAt(0) }}
                      </div>
                      {{ lead.lead_name }}
                    </div>
                  </td>
                  <td>
                    <div class="score-bar-wrap">
                      <div class="score-bar-track">
                        <div class="score-bar-fill"
                          :style="`width:${lead.score}%;background:${scoreColor(lead.score)}`" />
                      </div>
                      <span class="score-num">{{ lead.score }}</span>
                    </div>
                  </td>
                  <td><span class="badge" :class="`badge-${lead.tier.toLowerCase()}`">{{ lead.tier }}</span></td>
                  <td><span class="prob-value">{{ (lead.probability*100).toFixed(1) }}%</span></td>
                  <td>
                    <span class="badge" :class="lead.label==='Converted'?'badge-conv':'badge-cold'">
                      {{ lead.label==='Converted'?'✓ Converted':'✗ Won\'t Convert' }}
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- score distribution chart -->
        <div class="glass chart-card">
          <h2 class="card-title" style="margin-bottom:1.5rem">Score Distribution</h2>
          <ScoreChart :leads="demoLeads" v-if="demoLeads.length" />
          <div v-else class="empty-state">No data yet</div>

          <!-- tier donut summary -->
          <div class="tier-summary" v-if="demoLeads.length">
            <div class="tier-item" v-for="t in tierSummary" :key="t.label">
              <div class="tier-dot" :style="`background:${t.color}`" />
              <span>{{ t.label }}</span>
              <strong>{{ t.count }}</strong>
            </div>
          </div>
        </div>
      </div>

      <!-- feature importance -->
      <div class="glass feat-card" v-if="modelInfo">
        <h2 class="card-title">Model Feature Importance (XGBoost)</h2>
        <div class="feat-bars">
          <div v-for="(f,i) in modelInfo.feature_importance.slice(0,10)" :key="f.name"
            class="feat-row" :style="`animation-delay:${i*40}ms`">
            <span class="feat-name">{{ f.name }}</span>
            <div class="feat-track">
              <div class="feat-fill" :style="`width:${(f.importance/modelInfo.feature_importance[0].importance*100).toFixed(1)}%`"/>
            </div>
            <span class="feat-pct">{{ (f.importance*100).toFixed(2) }}%</span>
          </div>
        </div>
      </div>
    </main>

    <!-- ══════════════════════════════════════════════════════
         TAB: PREDICT
    ══════════════════════════════════════════════════════════ -->
    <main v-if="activeTab==='predict'" class="tab-content fade-up" style="animation-delay:.15s">
      <div class="predict-layout">
        <!-- form -->
        <div class="glass form-card">
          <h2 class="card-title">Predict Lead Score</h2>
          <p class="card-sub">Fill in the lead details below and click Predict.</p>

          <div class="form-grid">
            <div class="form-group">
              <label class="field-label">Lead Name</label>
              <input v-model="form.lead_name" placeholder="e.g. Nguyen Van A" />
            </div>

            <div class="form-group">
              <label class="field-label">Total Visits</label>
              <input type="number" v-model.number="form.TotalVisits" min="0" placeholder="0" />
            </div>

            <div class="form-group">
              <label class="field-label">Time on Website (s)</label>
              <input type="number" v-model.number="form.TotalTimeSpentOnWebsite" min="0" placeholder="0"/>
            </div>

            <div class="form-group">
              <label class="field-label">Page Views / Visit</label>
              <input type="number" v-model.number="form.PageViewsPerVisit" min="0" step="0.1" placeholder="0"/>
            </div>

            <div class="form-group">
              <label class="field-label">Activity Score</label>
              <input type="number" v-model.number="form.AsymmetriqueActivityScore" min="0" max="20" placeholder="15"/>
            </div>

            <div class="form-group">
              <label class="field-label">Profile Score</label>
              <input type="number" v-model.number="form.AsymmetriqueProfileScore" min="0" max="20" placeholder="15"/>
            </div>

            <div class="form-group">
              <label class="field-label">Lead Source</label>
              <select v-model="form.LeadSource">
                <option value="">Select…</option>
                <option v-for="s in leadSources" :key="s">{{ s }}</option>
              </select>
            </div>

            <div class="form-group">
              <label class="field-label">Lead Origin</label>
              <select v-model="form.LeadOrigin">
                <option value="">Select…</option>
                <option v-for="s in leadOrigins" :key="s">{{ s }}</option>
              </select>
            </div>

            <div class="form-group">
              <label class="field-label">Occupation</label>
              <select v-model="form.Occupation">
                <option value="">Select…</option>
                <option v-for="s in occupations" :key="s">{{ s }}</option>
              </select>
            </div>

            <div class="form-group">
              <label class="field-label">City</label>
              <select v-model="form.City">
                <option value="">Select…</option>
                <option v-for="s in cities" :key="s">{{ s }}</option>
              </select>
            </div>

            <div class="form-group">
              <label class="field-label">Lead Quality</label>
              <select v-model="form.LeadQuality">
                <option value="">Select…</option>
                <option v-for="s in leadQualities" :key="s">{{ s }}</option>
              </select>
            </div>

            <div class="form-group">
              <label class="field-label">Last Activity</label>
              <select v-model="form.LastActivity">
                <option value="">Select…</option>
                <option v-for="s in lastActivities" :key="s">{{ s }}</option>
              </select>
            </div>
          </div>

          <div class="form-actions">
            <button class="btn btn-primary" @click="predict" :disabled="predicting">
              <span v-if="predicting" class="spin-icon">⟳</span>
              <span v-else>🔮</span>
              {{ predicting ? 'Predicting…' : 'Predict Score' }}
            </button>
            <button class="btn btn-ghost" @click="resetForm">Reset</button>
          </div>

          <div v-if="predictError" class="error-banner">⚠ {{ predictError }}</div>
        </div>

        <!-- result panel -->
        <div class="result-panel">
          <div v-if="!predictResult" class="result-empty glass">
            <div class="empty-icon">🎯</div>
            <p>Your prediction result will appear here.</p>
            <p class="text-muted">Fill the form and click Predict.</p>
          </div>

          <ResultCard v-else :result="predictResult" />
        </div>
      </div>
    </main>

    <!-- ══════════════════════════════════════════════════════
         TAB: MODEL INFO
    ══════════════════════════════════════════════════════════ -->
    <main v-if="activeTab==='model'" class="tab-content fade-up" style="animation-delay:.15s">
      <div class="model-grid" v-if="modelInfo">

        <div class="glass metric-card">
          <h2 class="card-title">📊 Model Metrics</h2>
          <div class="metrics-list">
            <div class="metric-row">
              <span>AUC-ROC</span>
              <div class="metric-bar-wrap">
                <div class="metric-bar" :style="`width:${modelInfo.metrics.auc*100}%`"/>
                <strong>{{ modelInfo.metrics.auc }}</strong>
              </div>
            </div>
            <div class="metric-row">
              <span>Accuracy</span>
              <div class="metric-bar-wrap">
                <div class="metric-bar acc" :style="`width:${modelInfo.metrics.accuracy*100}%`"/>
                <strong>{{ (modelInfo.metrics.accuracy*100).toFixed(1) }}%</strong>
              </div>
            </div>
            <div class="metric-row">
              <span>F1 Score</span>
              <div class="metric-bar-wrap">
                <div class="metric-bar f1" :style="`width:${modelInfo.metrics.f1*100}%`"/>
                <strong>{{ modelInfo.metrics.f1 }}</strong>
              </div>
            </div>
            <div class="metric-row">
              <span>CV AUC (5-fold)</span>
              <div class="metric-bar-wrap">
                <div class="metric-bar cv" :style="`width:${modelInfo.metrics.cv_auc_mean*100}%`"/>
                <strong>{{ modelInfo.metrics.cv_auc_mean }} ± {{ modelInfo.metrics.cv_auc_std }}</strong>
              </div>
            </div>
            <div class="metric-row">
              <span>RF Baseline AUC</span>
              <div class="metric-bar-wrap">
                <div class="metric-bar rf" :style="`width:${modelInfo.metrics.baseline_rf_auc*100}%`"/>
                <strong>{{ modelInfo.metrics.baseline_rf_auc }}</strong>
              </div>
            </div>
          </div>
        </div>

        <div class="glass info-card">
          <h2 class="card-title">ℹ️ Model Details</h2>
          <table class="info-table">
            <tr><td>Algorithm</td><td><strong>{{ modelInfo.model_type }}</strong></td></tr>
            <tr><td>Train samples</td><td><strong>{{ modelInfo.train_samples.toLocaleString() }}</strong></td></tr>
            <tr><td>Test samples</td><td><strong>{{ modelInfo.test_samples.toLocaleString() }}</strong></td></tr>
            <tr><td>Features</td><td><strong>{{ modelInfo.n_features }}</strong></td></tr>
            <tr><td>Positive rate</td><td><strong>{{ (modelInfo.positive_rate*100).toFixed(1) }}%</strong></td></tr>
          </table>

          <h3 class="sub-title" style="margin-top:1.5rem">Confusion Matrix</h3>
          <div class="conf-matrix">
            <div class="conf-cell tp">TP {{ modelInfo.confusion_matrix[1][1] }}</div>
            <div class="conf-cell fp">FP {{ modelInfo.confusion_matrix[0][1] }}</div>
            <div class="conf-cell fn">FN {{ modelInfo.confusion_matrix[1][0] }}</div>
            <div class="conf-cell tn">TN {{ modelInfo.confusion_matrix[0][0] }}</div>
          </div>
        </div>

        <div class="glass feat-all-card">
          <h2 class="card-title">🏆 All Feature Importances</h2>
          <div class="feat-all-list">
            <div v-for="(f,i) in modelInfo.feature_importance" :key="f.name"
              class="feat-all-row">
              <span class="feat-rank">#{{ i+1 }}</span>
              <span class="feat-all-name">{{ f.name }}</span>
              <div class="feat-all-track">
                <div class="feat-all-fill"
                  :style="`width:${(f.importance/modelInfo.feature_importance[0].importance*100).toFixed(1)}%`"/>
              </div>
              <span class="feat-all-val">{{ (f.importance*100).toFixed(2) }}%</span>
            </div>
          </div>
        </div>
      </div>

      <div v-else class="loading-state">Loading model info…</div>
    </main>

    <!-- lead detail modal -->
    <Teleport to="body">
      <div v-if="selectedLead" class="modal-overlay" @click.self="selectedLead=null">
        <div class="modal-box glass fade-up">
          <button class="modal-close" @click="selectedLead=null">×</button>
          <ResultCard :result="selectedLead" />
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from './api.js'
import ScoreChart from './components/ScoreChart.vue'
import ResultCard from './components/ResultCard.vue'

// ── State ───────────────────────────────────────────────────
const activeTab    = ref('dashboard')
const apiOnline    = ref(false)
const modelInfo    = ref(null)
const demoLeads    = ref([])
const demoLoading  = ref(false)
const predicting   = ref(false)
const predictResult= ref(null)
const predictError = ref('')
const selectedLead = ref(null)

// ── Nav ─────────────────────────────────────────────────────
const tabs = [
  { id:'dashboard', label:'Dashboard',   icon:'<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/></svg>' },
  { id:'predict',   label:'Predict',     icon:'<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M12 8v4l3 3"/></svg>' },
  { id:'model',     label:'Model Info',  icon:'<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 20V10M12 20V4M6 20v-6"/></svg>' },
]

// ── Form ─────────────────────────────────────────────────────
const defaultForm = () => ({
  lead_name: '', TotalVisits:4, TotalTimeSpentOnWebsite:800,
  PageViewsPerVisit:3, AsymmetriqueActivityScore:15,
  AsymmetriqueProfileScore:16, LeadSource:'Google', LeadOrigin:'Landing Page Submission',
  Occupation:'Unemployed', City:'Mumbai', LeadQuality:'Might be', LastActivity:'Email Opened',
})
const form = ref(defaultForm())

const leadSources   = ['Google','Organic Search','Direct Traffic','Referral Sites','Olark Chat','Facebook','Email']
const leadOrigins   = ['Landing Page Submission','API','Lead Add Form']
const occupations   = ['Unemployed','Working Professional','Student','Businessman','Housewife']
const cities        = ['Mumbai','Thane & Outskirts','Other Cities','Other Metro Cities','Select','Other Cities of Maharashtra']
const leadQualities = ['High in Relevance','Might be','Not Sure','Low in Relevance','Worst']
const lastActivities= ['Email Opened','Page Visited on Website','Email Link Clicked','Form Submitted on Website','Had a Phone Conversation','Converted to Lead','Olark Chat Conversation','Unreachable','Email Bounced']

// ── Computed ─────────────────────────────────────────────────
const sortedDemoLeads = computed(() =>
  [...demoLeads.value].sort((a,b) => b.score - a.score)
)

const kpis = computed(() => {
  const leads = demoLeads.value
  if (!leads.length) return []
  const hot  = leads.filter(l=>l.tier==='Hot').length
  const conv = leads.filter(l=>l.label==='Converted').length
  const avg  = Math.round(leads.reduce((s,l)=>s+l.score,0)/leads.length)
  const top  = leads.reduce((m,l)=>l.score>m.score?l:m,leads[0])
  return [
    { label:'Total Leads',      value: leads.length, icon:'<svg width="20"height="20"viewBox="0 0 24 24"fill="none"stroke="currentColor"stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>', bg:'rgba(99,130,255,.15)' },
    { label:'Hot Leads 🔥',     value: hot, icon:'<svg width="20"height="20"viewBox="0 0 24 24"fill="none"stroke="#f43f5e"stroke-width="2"><path d="M12 2c0 0-4 4-4 9s4 8 4 8-4-3-4-8 2-7 4-9z"/><path d="M8 21c0 0 2-3 4-5s4-2 4 0-4 5-8 5z"/></svg>', bg:'rgba(244,63,94,.12)' },
    { label:'Avg Score',        value: avg, icon:'<svg width="20"height="20"viewBox="0 0 24 24"fill="none"stroke="#f7c948"stroke-width="2"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>', bg:'rgba(247,201,72,.12)' },
    { label:'Predicted Convert',value: conv,icon:'<svg width="20"height="20"viewBox="0 0 24 24"fill="none"stroke="#14b8a6"stroke-width="2"><polyline points="20 6 9 17 4 12"/></svg>', bg:'rgba(20,184,166,.12)' },
  ]
})

const tierSummary = computed(() => {
  const leads = demoLeads.value
  return [
    { label:'Hot',  color:'#f43f5e', count: leads.filter(l=>l.tier==='Hot').length },
    { label:'Warm', color:'#f97316', count: leads.filter(l=>l.tier==='Warm').length },
    { label:'Cold', color:'#64748b', count: leads.filter(l=>l.tier==='Cold').length },
  ]
})

// ── Helpers ───────────────────────────────────────────────────
function scoreColor(s) {
  if (s >= 70) return '#f43f5e'
  if (s >= 40) return '#f97316'
  return '#64748b'
}
const palette = ['#6382ff','#7c3aed','#f43f5e','#f97316','#14b8a6','#f7c948','#8b5cf6']
function avatarColor(name) {
  const i = (name||'').charCodeAt(0) % palette.length
  return palette[i]
}

// ── Actions ───────────────────────────────────────────────────
async function loadDemoLeads() {
  demoLoading.value = true
  try { demoLeads.value = await api.demoLeads() }
  catch(e) { console.error(e) }
  finally { demoLoading.value = false }
}

async function predict() {
  predicting.value  = true
  predictError.value = ''
  predictResult.value = null
  try {
    const body = {
      lead_name: form.value.lead_name || 'Anonymous',
      features: {
        TotalVisits:                    form.value.TotalVisits,
        'Total Time Spent on Website':  form.value.TotalTimeSpentOnWebsite,
        'Page Views Per Visit':          form.value.PageViewsPerVisit,
        'Asymmetrique Activity Score':   form.value.AsymmetriqueActivityScore,
        'Asymmetrique Profile Score':    form.value.AsymmetriqueProfileScore,
        'Lead Source':                   form.value.LeadSource,
        'Lead Origin':                   form.value.LeadOrigin,
        'What is your current occupation': form.value.Occupation,
        City:                            form.value.City,
        'Lead Quality':                  form.value.LeadQuality,
        'Last Activity':                 form.value.LastActivity,
        'Do Not Email':                  'No',
        'Do Not Call':                   'No',
      }
    }
    // Analyst app: prediction only (recording handled by the separate collector app)
    predictResult.value = await api.predict(body)
  } catch(e) {
    predictError.value = e.message || 'Prediction failed'
  } finally {
    predicting.value = false
  }
}

function resetForm() { form.value = defaultForm(); predictResult.value = null; predictError.value = '' }
function selectLead(lead) { selectedLead.value = lead }

// ── Init ─────────────────────────────────────────────────────
onMounted(async () => {
  try {
    await api.health(); apiOnline.value = true
    modelInfo.value = await api.modelInfo()
    loadDemoLeads()
  } catch(e) {
    console.warn('API offline:', e)
  }
})
</script>

<style scoped>
/* ── Shell / layout ──────────────────────────────── */
.app-shell {
  position: relative; min-height: 100vh;
  padding: 24px 24px 60px;
  max-width: 1400px; margin: 0 auto;
}

/* ── Background elements ─────────────────────────── */
.bg-grid {
  position: fixed; inset: 0; pointer-events: none; z-index: 0;
  background-image: linear-gradient(rgba(99,130,255,.04) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(99,130,255,.04) 1px, transparent 1px);
  background-size: 50px 50px;
}
.bg-orb {
  position: fixed; border-radius: 50%; filter: blur(100px);
  pointer-events: none; z-index: 0;
}
.orb-1 { width:500px;height:500px;top:-100px;left:-100px; background:rgba(99,130,255,.08); }
.orb-2 { width:400px;height:400px;bottom:-80px;right:-100px; background:rgba(124,58,237,.07); }
.orb-3 { width:300px;height:300px;top:40%;left:40%; background:rgba(20,184,166,.04); }

/* ── Header ──────────────────────────────────────── */
.app-header {
  position: relative; z-index: 10;
  display: flex; align-items: center; justify-content: space-between;
  padding: 16px 24px; margin-bottom: 16px;
}
.header-brand { display: flex; align-items: center; gap: 14px; }
.brand-icon {
  width:42px; height:42px; border-radius:12px;
  background: var(--accent-g);
  display: flex; align-items: center; justify-content: center;
  color:#fff; box-shadow: 0 4px 20px rgba(99,130,255,.4);
}
.brand-name { font-family:'Space Grotesk',sans-serif; font-size:1.25rem; font-weight:700; line-height:1.2; color:var(--text-1); }
.brand-ai { color:var(--accent); }
.brand-tag { font-size:.72rem; color:var(--text-3); margin-top:1px; }
.header-stats { display:flex; align-items:center; gap:10px; }
.stat-chip {
  display:flex; flex-direction:column; align-items:center;
  padding:6px 14px; background:var(--bg-3); border-radius:10px;
  border:1px solid var(--border);
}
.stat-label { font-size:.6rem; color:var(--text-3); text-transform:uppercase; letter-spacing:.06em; }
.stat-value { font-size:.9rem; font-weight:700; color:var(--text-1); }
.status-dot {
  width:10px; height:10px; border-radius:50%;
  animation: glow 2s ease-in-out infinite;
}
.status-dot.online { background:#22c55e; }
.status-dot.offline { background:var(--cold); animation:none; }

/* ── Nav ─────────────────────────────────────────── */
.app-nav {
  display:flex; gap:6px; margin-bottom:24px; position:relative; z-index:5;
}
.nav-tab {
  display:flex; align-items:center; gap:8px;
  padding:10px 20px; border-radius:var(--radius);
  background:var(--bg-2); border:1px solid var(--border);
  color:var(--text-2); font-size:.87rem; font-weight:500;
  cursor:pointer; transition:var(--transition);
}
.nav-tab:hover { color:var(--text-1); border-color:var(--border-h); }
.nav-tab.active {
  background:var(--accent-g); color:#fff; border-color:transparent;
  box-shadow:0 4px 18px rgba(99,130,255,.35);
}
.nav-icon { display:flex; align-items:center; }

/* ── Tab content ─────────────────────────────────── */
.tab-content { position:relative; z-index:5; }

/* ── KPI ─────────────────────────────────────────── */
.kpi-row { display:grid; grid-template-columns:repeat(4,1fr); gap:16px; margin-bottom:20px; }
.kpi-card { display:flex; align-items:center; gap:16px; padding:20px 24px; }
.kpi-icon {
  width:48px; height:48px; border-radius:14px;
  display:flex; align-items:center; justify-content: center;
  flex-shrink:0;
}
.kpi-value { font-size:2rem; font-weight:800; font-family:'Space Grotesk',sans-serif; line-height:1; color:var(--text-1); }
.kpi-label { font-size:.78rem; color:var(--text-3); margin-top:4px; font-weight:500; }

/* ── Dashboard grid ─────────────────────────────── */
.dashboard-grid { display:grid; grid-template-columns:1.6fr 1fr; gap:16px; margin-bottom:20px; }

/* ── Card commons ────────────────────────────────── */
.card-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:20px; }
.card-title { font-family:'Space Grotesk',sans-serif; font-size:1.05rem; font-weight:700; color:var(--text-1); }
.card-sub { font-size:.82rem; color:var(--text-3); margin-top:2px; margin-bottom:22px; }
.table-card { padding:24px; }
.chart-card  { padding:24px; }
.feat-card   { padding:24px; margin-top:0; }

/* ── Table ───────────────────────────────────────── */
.leads-table-wrap { overflow-x:auto; }
.leads-table { width:100%; border-collapse:collapse; font-size:.83rem; }
.leads-table th {
  text-align:left; padding:10px 12px;
  font-size:.7rem; font-weight:600; text-transform:uppercase;
  letter-spacing:.05em; color:var(--text-3);
  border-bottom:1px solid var(--border);
}
.lead-row {
  cursor:pointer; transition:var(--transition);
  border-bottom:1px solid rgba(99,130,255,.06);
}
.lead-row:hover { background:rgba(99,130,255,.06); }
.lead-row td { padding:11px 12px; vertical-align:middle; }
.lead-name-cell { display:flex; align-items:center; gap:10px; }
.avatar {
  width:30px; height:30px; border-radius:50%;
  display:flex; align-items:center; justify-content:center;
  font-size:.75rem; font-weight:700; color:#fff; flex-shrink:0;
}
.score-bar-wrap { display:flex; align-items:center; gap:8px; }
.score-bar-track { flex:1; height:6px; border-radius:3px; background:var(--bg-3); min-width:70px; }
.score-bar-fill  { height:100%; border-radius:3px; transition:width .8s ease; }
.score-num   { font-weight:700; font-size:.88rem; min-width:28px; }
.prob-value  { font-size:.88rem; color:var(--text-2); font-weight:600; }

/* ── Skeleton ────────────────────────────────────── */
.skeleton-rows { display:flex; flex-direction:column; gap:10px; }
.skeleton-row {
  height:44px; border-radius:8px;
  background:linear-gradient(90deg,var(--bg-3) 25%,var(--bg-2) 50%,var(--bg-3) 75%);
  background-size:400% 100%;
  animation:shimmer 1.5s ease infinite;
}

/* ── chart card ──────────────────────────────────── */
.tier-summary { display:flex; gap:18px; margin-top:24px; flex-wrap:wrap; }
.tier-item { display:flex; align-items:center; gap:8px; font-size:.83rem; color:var(--text-2); }
.tier-dot { width:10px; height:10px; border-radius:50%; }
.tier-item strong { color:var(--text-1); }

/* ── Feature importance ──────────────────────────── */
.feat-bars { display:flex; flex-direction:column; gap:12px; margin-top:18px; }
.feat-row {
  display:flex; align-items:center; gap:12px;
  animation:fadeUp .4s ease forwards; opacity:0;
}
.feat-name { font-size:.78rem; color:var(--text-2); min-width:220px; }
.feat-track { flex:1; height:7px; border-radius:4px; background:var(--bg-3); }
.feat-fill  { height:100%; border-radius:4px; background:var(--accent-g); transition:width 1s ease; }
.feat-pct   { font-size:.75rem; color:var(--text-3); min-width:46px; text-align:right; }

/* ── Predict tab ─────────────────────────────────── */
.predict-layout { display:grid; grid-template-columns:1.1fr 1fr; gap:20px; }
.form-card { padding:28px; }
.form-grid {
  display:grid; grid-template-columns:1fr 1fr;
  gap:16px; margin-bottom:24px; margin-top:8px;
}
.form-group { display:flex; flex-direction:column; gap:0; }
.form-actions { display:flex; gap:12px; }
.btn-sm { padding:7px 14px; font-size:.8rem; }
.error-banner {
  margin-top:12px; padding:10px 14px; border-radius:8px;
  background:rgba(244,63,94,.12); border:1px solid rgba(244,63,94,.3);
  color:#fb7185; font-size:.84rem;
}
.result-panel { display:flex; flex-direction:column; }
.result-empty {
  flex:1; display:flex; flex-direction:column;
  align-items:center; justify-content:center; padding:48px;
  text-align:center; gap:12px; color:var(--text-2);
}
.empty-icon { font-size:3rem; }
.text-muted { color:var(--text-3); font-size:.83rem; }

/* ── Model info tab ──────────────────────────────── */
.model-grid { display:grid; grid-template-columns:1fr 1fr; gap:16px; }
.model-grid > *:last-child { grid-column:1/-1; }
.metric-card, .info-card, .feat-all-card { padding:24px; }
.metrics-list { display:flex; flex-direction:column; gap:14px; margin-top:18px; }
.metric-row { display:grid; grid-template-columns:180px 1fr; align-items:center; gap:12px; font-size:.85rem; color:var(--text-2); }
.metric-bar-wrap { display:flex; align-items:center; gap:10px; }
.metric-bar { height:8px; border-radius:4px; background:var(--accent-g); transition:width 1s ease; min-width:4px; }
.metric-bar.acc { background:linear-gradient(90deg,#14b8a6,#06b6d4); }
.metric-bar.f1  { background:linear-gradient(90deg,#f7c948,#f97316); }
.metric-bar.cv  { background:linear-gradient(90deg,#8b5cf6,#6382ff); }
.metric-bar.rf  { background:linear-gradient(90deg,#64748b,#94a3b8); }
.info-table { width:100%; border-collapse:collapse; margin-top:14px; }
.info-table td { padding:9px 0; border-bottom:1px solid var(--border); font-size:.84rem; color:var(--text-2); }
.info-table td:first-child { color:var(--text-3); }
.info-table td strong { color:var(--text-1); }
.sub-title { font-size:.85rem; font-weight:700; color:var(--text-2); text-transform:uppercase; letter-spacing:.05em; }
.conf-matrix { display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-top:12px; }
.conf-cell { padding:12px; border-radius:10px; text-align:center; font-size:.85rem; font-weight:700; }
.conf-cell.tp { background:rgba(20,184,166,.18); color:#2dd4bf; }
.conf-cell.fp { background:rgba(244,63,94,.12); color:#fb7185; }
.conf-cell.fn { background:rgba(249,115,22,.12); color:#fb923c; }
.conf-cell.tn { background:rgba(99,130,255,.12); color:#93c5fd; }
.feat-all-list { display:flex; flex-direction:column; gap:10px; margin-top:16px; }
.feat-all-row { display:flex; align-items:center; gap:10px; }
.feat-rank { font-size:.72rem; color:var(--text-3); min-width:28px; }
.feat-all-name { font-size:.8rem; color:var(--text-2); min-width:180px; }
.feat-all-track { flex:1; height:6px; border-radius:3px; background:var(--bg-3); }
.feat-all-fill { height:100%; border-radius:3px; background:var(--accent-g); }
.feat-all-val { font-size:.75rem; color:var(--text-3); min-width:46px; text-align:right; }

/* ── Modal ───────────────────────────────────────── */
.modal-overlay {
  position:fixed; inset:0; z-index:100;
  background:rgba(0,0,0,.7); backdrop-filter:blur(6px);
  display:flex; align-items:center; justify-content:center; padding:20px;
}
.modal-box { padding:32px; max-width:520px; width:100%; position:relative; }
.modal-close {
  position:absolute; top:14px; right:18px;
  background:none; border:none; font-size:1.5rem;
  color:var(--text-3); cursor:pointer; line-height:1;
}
.modal-close:hover { color:var(--text-1); }

/* ── Misc ────────────────────────────────────────── */
.spin-icon { display:inline-block; animation:spin .8s linear infinite; }
.empty-state { text-align:center; padding:48px; color:var(--text-3); }
.loading-state { text-align:center; padding:60px; color:var(--text-3); }

/* ── Responsive ─────────────────────────────────── */
@media (max-width:1024px) {
  .kpi-row { grid-template-columns:repeat(2,1fr); }
  .dashboard-grid { grid-template-columns:1fr; }
  .predict-layout { grid-template-columns:1fr; }
  .model-grid { grid-template-columns:1fr; }
}
@media (max-width:640px) {
  .app-shell { padding:12px 12px 48px; }
  .kpi-row { grid-template-columns:1fr 1fr; }
  .form-grid { grid-template-columns:1fr; }
  .header-stats { display:none; }
}
</style>
