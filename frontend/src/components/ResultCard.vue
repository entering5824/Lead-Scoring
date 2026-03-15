<template>
  <div class="result-card">
    <!-- score ring -->
    <div class="score-hero">
      <div class="score-ring-wrap">
        <svg class="score-ring" viewBox="0 0 120 120" width="160" height="160">
          <circle class="ring-bg" cx="60" cy="60" r="52" />
          <circle class="ring-fill" cx="60" cy="60" r="52"
            :stroke="ringColor"
            :stroke-dasharray="`${circumference * result.score / 100} ${circumference}`"
            stroke-dashoffset="0"
          />
        </svg>
        <div class="score-center">
          <span class="score-big">{{ result.score }}</span>
          <span class="score-unit">/ 100</span>
        </div>
      </div>

      <div class="score-meta">
        <h3 class="lead-display-name">{{ result.lead_name || 'Lead' }}</h3>
        <div class="score-badges">
          <span class="badge" :class="`badge-${result.tier.toLowerCase()}`">
            {{ tierIcon(result.tier) }} {{ result.tier }}
          </span>
          <span class="badge" :class="result.label==='Converted'?'badge-conv':'badge-cold'">
            {{ result.label === 'Converted' ? '✓' : '✗' }} {{ result.label }}
          </span>
        </div>
        <div class="prob-row">
          <span class="prob-label">Conversion probability</span>
          <span class="prob-big" :style="`color:${ringColor}`">{{ (result.probability*100).toFixed(1) }}%</span>
        </div>
      </div>
    </div>

    <!-- gauge strip -->
    <div class="gauge-wrap">
      <div class="gauge-strip">
        <div class="gauge-cold"  />
        <div class="gauge-warm"  />
        <div class="gauge-hot"   />
        <div class="gauge-needle" :style="`left:${result.score}%`" />
      </div>
      <div class="gauge-labels">
        <span>Cold</span><span>Warm</span><span>Hot</span>
      </div>
    </div>

    <!-- top factors -->
    <div class="factors-section">
      <h4 class="factors-title">Top Decision Factors</h4>
      <div v-for="(f,i) in result.top_factors" :key="f.feature" class="factor-row" :style="`animation-delay:${i*60}ms`">
        <div class="factor-info">
          <span class="factor-name">{{ f.feature }}</span>
          <span class="factor-val">{{ formatVal(f.raw_value) }}</span>
        </div>
        <div class="factor-bar-track">
          <div class="factor-bar-fill" :style="`width:${(f.importance/result.top_factors[0].importance*100).toFixed(0)}%`"/>
        </div>
        <span class="factor-imp">{{ (f.importance*100).toFixed(2) }}%</span>
      </div>
    </div>

    <!-- inference -->
    <div class="infer-row">
      <span class="infer-text">⚡ Inference: {{ result.inference_ms }}ms</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
const props = defineProps({ result: Object })

const circumference = 2 * Math.PI * 52

const ringColor = computed(() => {
  const s = props.result.score
  if (s >= 70) return '#f43f5e'
  if (s >= 40) return '#f97316'
  return '#64748b'
})

function tierIcon(t) {
  return t==='Hot'?'🔥': t==='Warm'?'🌡️':'🧊'
}
function formatVal(v) {
  if (v === null || v === undefined) return '—'
  return Number.isInteger(v) ? v : v.toFixed(2)
}
</script>

<style scoped>
.result-card { display:flex; flex-direction:column; gap:20px; }

.score-hero { display:flex; align-items:center; gap:28px; }
.score-ring-wrap { position:relative; flex-shrink:0; }
.score-ring { transform:rotate(-90deg); }
.ring-bg   { fill:none; stroke:var(--bg-3); stroke-width:9; }
.ring-fill {
  fill:none; stroke-width:9; stroke-linecap:round;
  transition:stroke-dasharray 1s cubic-bezier(0.4,0,0.2,1);
}
.score-center {
  position:absolute; inset:0;
  display:flex; flex-direction:column; align-items:center; justify-content:center;
}
.score-big  { font-size:2.8rem; font-weight:800; font-family:'Space Grotesk',sans-serif; line-height:1; color:var(--text-1); }
.score-unit { font-size:.72rem; color:var(--text-3); margin-top:2px; }

.score-meta { display:flex; flex-direction:column; gap:10px; }
.lead-display-name { font-size:1.15rem; font-weight:700; font-family:'Space Grotesk',sans-serif; color:var(--text-1); }
.score-badges { display:flex; gap:8px; flex-wrap:wrap; }
.prob-row { display:flex; align-items:baseline; gap:10px; margin-top:4px; }
.prob-label { font-size:.78rem; color:var(--text-3); }
.prob-big   { font-size:1.5rem; font-weight:800; font-family:'Space Grotesk',sans-serif; }

/* gauge */
.gauge-wrap { display:flex; flex-direction:column; gap:4px; }
.gauge-strip { position:relative; height:10px; border-radius:5px; overflow:visible; display:flex; }
.gauge-cold { flex:0 0 40%; background:#64748b; border-radius:5px 0 0 5px; }
.gauge-warm { flex:0 0 30%; background:#f97316; }
.gauge-hot  { flex:0 0 30%; background:#f43f5e; border-radius:0 5px 5px 0; }
.gauge-needle {
  position:absolute; top:-4px;
  width:3px; height:18px; background:#fff; border-radius:2px;
  transform:translateX(-50%); transition:left 1s ease;
  box-shadow:0 0 6px rgba(255,255,255,.6);
}
.gauge-labels { display:flex; justify-content:space-between; font-size:.68rem; color:var(--text-3); padding:0 2px; }

/* factors */
.factors-section { display:flex; flex-direction:column; gap:10px; }
.factors-title { font-size:.78rem; font-weight:700; color:var(--text-3); text-transform:uppercase; letter-spacing:.06em; }
.factor-row {
  display:grid; grid-template-columns:1fr 2fr auto;
  align-items:center; gap:10px;
  animation:fadeUp .4s ease forwards; opacity:0;
}
.factor-info { display:flex; flex-direction:column; }
.factor-name { font-size:.78rem; color:var(--text-2); font-weight:500; }
.factor-val  { font-size:.7rem; color:var(--text-3); }
.factor-bar-track { height:6px; border-radius:3px; background:var(--bg-3); }
.factor-bar-fill  { height:100%; border-radius:3px; background:var(--accent-g); transition:width .8s ease; }
.factor-imp  { font-size:.72rem; color:var(--text-3); min-width:46px; text-align:right; }

/* infer */
.infer-row { text-align:right; }
.infer-text { font-size:.7rem; color:var(--text-3); }
</style>
