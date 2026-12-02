<template>
  <div class="fa-full-height verify-list-page">
    <ElCard shadow="never">
      <template #header>
        <span>名单核验 · M1 探针</span>
      </template>
      <p>插件路由、菜单与权限已就绪。正式作业列表、上传与筛选将在 M3 实现。</p>
      <ElSpace wrap>
        <ElButton type="primary" :loading="loading" @click="testPing">测试探针</ElButton>
        <ElTag type="success" effect="plain">GET /verify/ping</ElTag>
      </ElSpace>

      <ElAlert v-if="error" class="mt-4" type="error" :title="error" :closable="false" show-icon />

      <ElDescriptions v-if="result" class="mt-4" :column="2" border>
        <ElDescriptionsItem label="code">{{ result.code }}</ElDescriptionsItem>
        <ElDescriptionsItem label="status_code">{{ result.status_code }}</ElDescriptionsItem>
        <ElDescriptionsItem label="msg">{{ result.msg }}</ElDescriptionsItem>
        <ElDescriptionsItem label="success">{{ result.success }}</ElDescriptionsItem>
        <ElDescriptionsItem label="pong">{{ result.data?.pong }}</ElDescriptionsItem>
        <ElDescriptionsItem label="username">{{ result.data?.username || "-" }}</ElDescriptionsItem>
      </ElDescriptions>
    </ElCard>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { ElMessage } from "element-plus";
import VerifyAPI, { type VerifyPingData } from "@/api/module_verify";

defineOptions({ name: "VerifyList" });

const loading = ref(false);
const result = ref<ApiResponse<VerifyPingData> | null>(null);
const error = ref("");

async function testPing() {
  loading.value = true;
  error.value = "";
  result.value = null;
  try {
    const response = await VerifyAPI.ping();
    result.value = response.data;
    ElMessage.success("探针调用成功");
  } catch (e) {
    error.value = e instanceof Error ? e.message : "探针调用失败";
  } finally {
    loading.value = false;
  }
}
</script>
