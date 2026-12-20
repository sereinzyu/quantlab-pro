<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const isDetail = computed(() => Boolean(route.meta.detail))
const active = computed(() => route.path)

const tabs = [
  { path: '/quotes', label: '行情', icon: 'chart' },
  { path: '/watchlist', label: '自选', icon: 'star' },
  { path: '/market', label: '市场', icon: 'grid' },
  { path: '/research', label: '研究', icon: 'pulse' },
  { path: '/profile', label: '我的', icon: 'user' },
]
function go(p: string) { router.push(p) }
</script>

<template>
  <div id="phone-shell">
    <div v-if="!isDetail" class="app-header">
      <div class="brand">QuantLab <i>Pro</i></div>
      <span class="sub">A 股行情 · 量化研究</span>
      <span class="spacer"></span>
      <span class="sub">同花顺公开行情</span>
    </div>

    <router-view />

    <nav v-if="!isDetail" class="tabbar" aria-label="主导航">
      <button v-for="t in tabs" :key="t.path" class="tab" :class="{ on: active === t.path }"
              @click="go(t.path)" :aria-current="active === t.path ? 'page' : undefined">
        <svg class="ico" width="20" height="20" viewBox="0 0 24 24" fill="none"
             stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
          <template v-if="t.icon === 'chart'">
            <path d="M4 19V9M10 19V5M16 19v-7M22 19H2" />
          </template>
          <template v-else-if="t.icon === 'star'">
            <path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z" />
          </template>
          <template v-else-if="t.icon === 'grid'">
            <rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" />
            <rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" />
          </template>
          <template v-else-if="t.icon === 'pulse'">
            <path d="M2 13h4l3-8 4 14 3-7h6" />
          </template>
          <template v-else>
            <circle cx="12" cy="8" r="4" /><path d="M4 21c0-4 3.5-6.5 8-6.5s8 2.5 8 6.5" />
          </template>
        </svg>
        <span>{{ t.label }}</span>
      </button>
    </nav>
  </div>
</template>
