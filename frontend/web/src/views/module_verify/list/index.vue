<template>
  <div class="fa-full-height verify-list-page">
    <ElCard shadow="never">
      <template #header>
        <span>名单核验 · M1 探针</span>
      </template>
      <p>插件路由与菜单已就绪。作业列表、上传与筛选将在后续里程碑实现。</p>
      <p>
        <ElTag type="success" effect="plain">GET /verify/ping 已注册</ElTag>
      </p>
    </ElCard>
  </div>
</template>

<script setup lang="ts">
defineOptions({ name: "VerifyList" });
</script>
