<template>
  <div class="chart-wrap">
    <!-- Mini bar chart of score distribution -->
    <div class="bars-wrap">
      <div v-for="(bucket, i) in buckets" :key="i" class="bucket">
        <div class="bar-col">
          <div class="bar"
            :style="`height:${maxCount ? (bucket.count/maxCount*100) : 0}%;background:${bucket.color}`"
            :title="`${bucket.label}: ${bucket.count} leads`"
          />
        </div>
        <span class="bucket-label">{{ bucket.label }}</span>
        <span class="bucket-count">{{ bucket.count }}</span>
      </div>
    </div>

    <!-- scatter mini viz -->
    <div class="scatter-wrap" v-if="leads.length">
      <div class="scatter-title">Score scatter</div>
      <div class="scatter-field">
        <div v-for="lead in leads" :key="lead.lead_name"
          class="scatter-dot"
          :title="`${lead.lead_name}: ${lead.score}`"
          :style="{
            left: `${lead.score}%`,
            top:  `${50 + (hashName(lead.lead_name) % 40) - 20}%`,
            background: dotColor(lead.tier),
          }"
        />
        <!-- threshold line at 50 -->
        <div class="threshold-line" />
        <span class="threshold-label">50</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
const props = defineProps({ leads: Array })

// 10-bucket distribution
const buckets = computed(() => {
  const b = Array.from({ length:10 }, (_,i) => ({
    label: `${i*10}-${i*10+9}`,
    min: i*10, max: i*10+9,
    count: 0,
    color: i >= 7 ? '#f43f5e' : i >= 4 ? '#f97316' : '#64748b'
  }))
  props.leads.forEach(l => {
    const idx = Math.min(9, Math.floor(l.score / 10))
    b[idx].count++
  })
  return b
})

const maxCount = computed(() => Math.max(...buckets.value.map(b => b.count), 1))

function dotColor(tier) {
  return tier === 'Hot' ? '#f43f5e' : tier === 'Warm' ? '#f97316' : '#64748b'
}

function hashName(name = '') {
  let h = 0
  for (let i = 0; i < name.length; i++) h = (h * 31 + name.charCodeAt(i)) | 0
  return Math.abs(h)
}
</script>

<style scoped>
.chart-wrap { display:flex; flex-direction:column; gap:20px; }

/* bar chart */
.bars-wrap { display:flex; align-items:flex-end; gap:4px; height:100px; }
.bucket { display:flex; flex-direction:column; align-items:center; gap:3px; flex:1; height:100%; }
.bar-col { flex:1; width:100%; display:flex; align-items:flex-end; }
.bar { width:100%; min-height:2px; border-radius:3px 3px 0 0; transition:height 1s ease; }
.bucket-label { font-size:.52rem; color:var(--text-3); writing-mode:vertical-rl; transform:rotate(180deg); white-space:nowrap; }
.bucket-count { font-size:.62rem; color:var(--text-2); font-weight:600; }

/* scatter */
.scatter-wrap { }
.scatter-title { font-size:.72rem; color:var(--text-3); margin-bottom:8px; text-transform:uppercase; letter-spacing:.05em; }
.scatter-field { position:relative; height:60px; background:var(--bg-3); border-radius:8px; overflow:hidden; }
.scatter-dot {
  position:absolute; width:8px; height:8px; border-radius:50%;
  transform:translate(-50%,-50%); opacity:.85;
  transition:all .3s ease;
}
.scatter-dot:hover { transform:translate(-50%,-50%) scale(1.5); opacity:1; z-index:2; }
.threshold-line {
  position:absolute; top:0; bottom:0; left:50%; width:2px;
  background:rgba(255,255,255,.15); border-left:1px dashed rgba(255,255,255,.2);
}
.threshold-label {
  position:absolute; top:4px; left:calc(50% + 4px);
  font-size:.6rem; color:var(--text-3);
}
</style>
