<script setup lang="ts">
import { computed } from 'vue'
import { RouterView, useRoute } from 'vue-router'
import AppHeader from '@/components/AppHeader.vue'

const route = useRoute()
const showHeader = computed(() => !route.meta.bare)
</script>

<template>
  <AppHeader v-if="showHeader" />
  <main :class="{ 'main-bare': !showHeader }">
    <RouterView />
  </main>
</template>

<style scoped>
main {
  min-height: calc(100vh - 64px);
}

main.main-bare {
  min-height: 100vh;
}
</style>
