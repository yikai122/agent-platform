<!-- 名单核验：作业列表（M3 词法基线） -->
<template>
  <FaTablePage
    v-model:show-search-bar="showSearchBar"
    v-model:columns="columnChecks"
    :loading="loading"
    @refresh="refreshData"
  >
    <template #search>
      <FaSearchBar
        v-show="showSearchBar"
        v-model="searchForm"
        :items="searchItems"
        :show-expand="false"
        :show-reset="true"
        :show-search="true"
        :default-expanded="false"
        @search="handleSearch"
        @reset="onResetSearch"
      />
    </template>

    <template #header-left>
      <ElButton v-hasPerm="['module_verify:job:create']" type="primary" @click="openUploadDialog">
        <ElIcon><FaSvgIcon icon="ri:upload-2-line" /></ElIcon>
        上传核验名单
      </ElButton>
    </template>

    <FaTable
      mobile-cards
      :loading="loading"
      :error="error"
      :data="data"
      :columns="columns"
      :pagination="pagination"
      @retry="getData"
      @pagination:size-change="handleSizeChange"
      @pagination:current-change="handleCurrentChange"
    >
      <template #empty>
        <FaEmptyState
          icon="ri:shield-check-line"
          title="还没有核验作业"
          description="上传 CSV / XLSX 名单后，这里会展示 AUTO / MULTI / UNABLE 三档结论与原因码"
        />
      </template>
      <template #mobile-card="{ row }">
        <div class="flex items-start justify-between gap-2">
          <div class="min-w-0">
            <div class="text-sm font-medium truncate">{{ row.name }}</div>
            <div class="mt-0.5 text-xs text-g-600">
              {{ row.total_rows }} 行 · {{ row.data_source || "—" }}
            </div>
          </div>
          <FaStatusTag :type="jobStatusTagType(row.status)" :label="jobStatusLabel(row.status)" />
        </div>
        <div class="grid grid-cols-2 gap-x-3 gap-y-1.5 mt-3 text-xs text-g-600">
          <span class="col-span-2">数据集：{{ row.dataset_version || "—" }}</span>
          <span class="col-span-2"
            >{{ $t("common.create") }}：{{ formatDateTime(row.created_time) }}</span
          >
        </div>
        <div class="mobile-card-actions">
          <ElButton link type="primary" size="small" @click="openDetailDialog(row)">
            {{ $t("common.detail") }}
          </ElButton>
        </div>
      </template>
    </FaTable>

    <template #dialogs>
      <!-- 上传核验名单 -->
      <FaDialog
        v-model="uploadDialog.visible"
        title="上传核验名单"
        size="lg"
        form-mode="create"
        confirm-text="导入并判定"
        :confirm-loading="uploadDialog.loading"
        @confirm="submitUpload"
        @cancel="closeUploadDialog"
        @close="closeUploadDialog"
      >
        <ElForm label-width="96px" label-position="right" @submit.prevent>
          <ElFormItem label="作业名称" required>
            <ElInput
              v-model="uploadDialog.name"
              maxlength="255"
              clearable
              placeholder="例如：2026-12 供应商名单"
            />
          </ElFormItem>
          <ElFormItem label="名单文件" required>
            <ElUpload
              v-model:file-list="uploadDialog.fileList"
              class="w-full"
              drag
              :auto-upload="false"
              accept=".csv,.xlsx"
              :on-change="handleFileChange"
              :on-remove="handleFileRemove"
            >
              <ElIcon class="el-icon--upload"><FaSvgIcon icon="ri:upload-cloud-2-line" /></ElIcon>
              <div class="el-upload__text">拖拽文件到此处，或 <em>点击选择</em></div>
              <template #tip>
                <div class="el-upload__tip">
                  支持 .csv / .xlsx，单文件 ≤10MB、≤10000 行；首行为表头，需包含公司名称（或
                  name）列，可选国家/地区列
                </div>
              </template>
            </ElUpload>
          </ElFormItem>
        </ElForm>
      </FaDialog>

      <!-- 作业详情与行结果 -->
      <FaDialog
        v-model="detailDialog.visible"
        :title="`作业详情 · ${detailDialog.job?.name ?? ''}`"
        size="xl"
        form-mode="detail"
        @close="detailDialog.visible = false"
      >
        <div v-loading="detailDialog.loading" class="flex flex-col gap-4">
          <div class="flex flex-wrap gap-2">
            <FaStatusTag type="success" :label="`AUTO ${detailDialog.job?.counts?.AUTO ?? 0}`" />
            <FaStatusTag type="warning" :label="`MULTI ${detailDialog.job?.counts?.MULTI ?? 0}`" />
            <FaStatusTag type="info" :label="`UNABLE ${detailDialog.job?.counts?.UNABLE ?? 0}`" />
            <FaStatusTag
              type="primary"
              :label="`已判定 ${detailDialog.job?.decided_rows ?? 0} / ${detailDialog.job?.total_rows ?? 0}`"
            />
          </div>

          <FaDescriptions
            :column="3"
            :data="detailDialog.job ?? {}"
            :items="detailItems"
            label-width="110px"
          >
            <template #status="{ row }">
              <FaStatusTag
                :type="jobStatusTagType(String(row?.status ?? ''))"
                :label="jobStatusLabel(String(row?.status ?? ''))"
              />
            </template>
            <template #elapsed_ms="{ row }">
              {{ formatElapsed(Number(row?.elapsed_ms ?? 0)) }}
            </template>
          </FaDescriptions>

          <div class="flex flex-wrap items-center gap-3">
            <ElRadioGroup v-model="rowFilter.verdict" @change="onRowFilterChange">
              <ElRadioButton value="">全部</ElRadioButton>
              <ElRadioButton value="AUTO">AUTO</ElRadioButton>
              <ElRadioButton value="MULTI">MULTI</ElRadioButton>
              <ElRadioButton value="UNABLE">UNABLE</ElRadioButton>
            </ElRadioGroup>
            <ElSelect
              v-model="rowFilter.reason_code"
              class="w-56"
              clearable
              placeholder="按原因码筛选"
              @change="onRowFilterChange"
            >
              <ElOption
                v-for="item in REASON_OPTIONS"
                :key="item.value"
                :value="item.value"
                :label="item.label"
              />
            </ElSelect>
          </div>

          <FaTable
            :loading="rows.loading"
            :error="rows.error"
            :data="rows.items"
            :columns="rowColumns"
            :pagination="rows.pagination"
            empty-text="当前筛选没有行结果"
            @retry="loadRows"
            @pagination:current-change="handleRowPageChange"
          />
        </div>
      </FaDialog>
    </template>
  </FaTablePage>
</template>

<script setup lang="ts">
import type { UploadFile, UploadUserFile } from "element-plus";
import { ElMessage } from "element-plus";
import {
  formatDateTime,
  renderTableOperationCell,
  resolveStatusColumns,
  type TableOperationAction,
} from "@utils";
import VerifyAPI, {
  type VerifyJob,
  type VerifyJobDetail,
  type VerifyRow,
  type VerifyVerdict,
} from "@/api/module_verify";
import type { ColumnOption } from "@/types/component";
import FaTable from "@/components/tables/fa-table/index.vue";
import FaDialog from "@/components/modal/fa-dialog/index.vue";
import FaDescriptions from "@/components/display/fa-descriptions/index.vue";

defineOptions({
  // 与菜单 route_name 一致：KeepAlive 的 include/exclude 按组件 name 匹配
  name: "VerifyList",
  inheritAttrs: false,
});

// ─── 常量 ───
const JOB_STATUS_MAP: Record<
  string,
  { label: string; type: "primary" | "success" | "warning" | "danger" | "info" }
> = {
  PENDING: { label: "排队中", type: "info" },
  RUNNING: { label: "运行中", type: "primary" },
  DONE: { label: "已完成", type: "success" },
  FAILED: { label: "失败", type: "danger" },
  CANCELED: { label: "已取消", type: "info" },
};

function jobStatusLabel(status?: string | null) {
  return (status && JOB_STATUS_MAP[status]?.label) || status || "—";
}

function jobStatusTagType(
  status?: string | null
): "primary" | "success" | "warning" | "danger" | "info" {
  return (status && JOB_STATUS_MAP[status]?.type) || "info";
}

/** 原因码闭集（与 kernel/reasons.py 对齐），仅用于筛选展示 */
const REASON_OPTIONS = [
  { value: "INPUT_NAME_MISSING", label: "名称为空（INPUT_NAME_MISSING）" },
  { value: "NO_CANDIDATE", label: "无候选（NO_CANDIDATE）" },
  { value: "LOW_CONFIDENCE", label: "相似度不足（LOW_CONFIDENCE）" },
  { value: "CANDIDATE_OVERFLOW", label: "候选过多（CANDIDATE_OVERFLOW）" },
  { value: "COUNTRY_MISMATCH", label: "辖区不符（COUNTRY_MISMATCH）" },
  { value: "MODEL_UNAVAILABLE", label: "模型不可用（MODEL_UNAVAILABLE）" },
  { value: "TOOL_TIMEOUT", label: "工具超时（TOOL_TIMEOUT）" },
  { value: "TOOL_ERROR", label: "工具错误（TOOL_ERROR）" },
  { value: "AGENT_TIMEOUT", label: "Agent 超时（AGENT_TIMEOUT）" },
  { value: "AGENT_STEP_LIMIT_REACHED", label: "步数超限（AGENT_STEP_LIMIT_REACHED）" },
  { value: "AGENT_LOOP_DETECTED", label: "检出循环（AGENT_LOOP_DETECTED）" },
  { value: "AGENT_OUTPUT_INVALID", label: "输出非法（AGENT_OUTPUT_INVALID）" },
  { value: "AGENT_BUDGET_EXHAUSTED", label: "预算耗尽（AGENT_BUDGET_EXHAUSTED）" },
  { value: "EXPAND_LIMIT_REACHED", label: "扩查超限（EXPAND_LIMIT_REACHED）" },
  { value: "JOB_TIMEOUT", label: "作业超时（JOB_TIMEOUT）" },
  { value: "EXECUTOR_CRASH", label: "执行器崩溃（EXECUTOR_CRASH）" },
  { value: "TRACE_WRITE_FAILED", label: "Trace 写入失败（TRACE_WRITE_FAILED）" },
  { value: "TRACE_MISSING", label: "Trace 缺失（TRACE_MISSING）" },
  { value: "REPLAY_MISMATCH", label: "重放不一致（REPLAY_MISMATCH）" },
  { value: "DATA_SOURCE_UNAVAILABLE", label: "参考数据不可用（DATA_SOURCE_UNAVAILABLE）" },
  { value: "DATA_VERSION_MISSING", label: "数据版本缺失（DATA_VERSION_MISSING）" },
  { value: "DATA_QUALITY_CONFLICT", label: "数据质量冲突（DATA_QUALITY_CONFLICT）" },
];

function formatElapsed(ms: number) {
  if (!ms) return "—";
  return ms >= 1000 ? `${(ms / 1000).toFixed(2)} s` : `${ms} ms`;
}

// ─── 搜索 ───
type VerifySearchForm = { name?: string; status?: string };

const searchForm = ref<VerifySearchForm>({ name: undefined, status: undefined });
const showSearchBar = ref(true);

const searchItems = [
  {
    label: "作业名称",
    key: "name",
    type: "input",
    props: { placeholder: "支持模糊匹配", clearable: true },
    span: 6,
  },
  {
    label: "作业状态",
    key: "status",
    type: "select",
    props: {
      placeholder: "请选择状态",
      clearable: true,
      options: Object.entries(JOB_STATUS_MAP).map(([value, item]) => ({
        label: item.label,
        value,
      })),
    },
    span: 6,
  },
];

// ─── 列表 ───
const {
  columns,
  columnChecks,
  data,
  loading,
  error,
  pagination,
  getData,
  replaceSearchParams,
  resetSearchParams,
  handleSizeChange,
  handleCurrentChange,
  refreshData,
} = useTable({
  core: {
    apiFn: VerifyAPI.getJobList,
    apiParams: { page_no: 1, page_size: 10, name: undefined, status: undefined },
    columnsFactory: resolveStatusColumns((): ColumnOption<VerifyJob>[] => [
      { type: "globalIndex", width: 56, label: "序号" },
      { prop: "name", label: "作业名称", minWidth: 200, showOverflowTooltip: true },
      {
        prop: "status",
        label: "状态",
        width: 100,
        status: {
          PENDING: { type: "info", text: "排队中" },
          RUNNING: { type: "primary", text: "运行中" },
          DONE: { type: "success", text: "已完成" },
          FAILED: { type: "danger", text: "失败" },
          CANCELED: { type: "info", text: "已取消" },
        },
      },
      { prop: "total_rows", label: "行数", width: 90 },
      {
        prop: "dataset_version",
        label: "数据集版本",
        minWidth: 180,
        showOverflowTooltip: true,
      },
      { prop: "data_version", label: "数据版本", width: 170, showOverflowTooltip: true },
      { prop: "rule_version", label: "规则版本", width: 90 },
      {
        prop: "elapsed_ms",
        label: "耗时",
        width: 100,
        formatter: (row: VerifyJob) => formatElapsed(row.elapsed_ms ?? 0),
      },
      {
        prop: "created_time",
        label: "创建时间",
        width: 190,
        formatter: (row: VerifyJob) => formatDateTime(row.created_time),
        sortable: true,
        showOverflowTooltip: true,
      },
      {
        prop: "operation",
        label: "操作",
        width: 160,
        fixed: "right",
        align: "center",
        formatter: (row: VerifyJob) => renderJobOperationCell(row),
      },
    ]),
  },
});

function renderJobOperationCell(row: VerifyJob) {
  const actions: TableOperationAction[] = [
    {
      key: "detail",
      label: "明细",
      artType: "view",
      perm: "module_verify:job:query",
      run: () => void openDetailDialog(row),
    },
  ];
  return renderTableOperationCell(actions, {
    wrapperClass: "inline-flex items-center justify-center gap-1 whitespace-nowrap",
  });
}

const handleSearch = async (params: VerifySearchForm) => {
  replaceSearchParams({
    name: params.name || undefined,
    status: params.status || undefined,
  } as Record<string, unknown>);
  await getData();
};

const onResetSearch = async () => {
  searchForm.value = { name: undefined, status: undefined };
  await resetSearchParams();
};

// ─── 上传 ───
const uploadDialog = reactive({
  visible: false,
  loading: false,
  name: "",
  fileList: [] as UploadUserFile[],
});

function openUploadDialog() {
  uploadDialog.name = "";
  uploadDialog.fileList = [];
  uploadDialog.visible = true;
}

function closeUploadDialog() {
  if (uploadDialog.loading) return;
  uploadDialog.visible = false;
  uploadDialog.fileList = [];
}

function handleFileChange(file: UploadFile) {
  uploadDialog.fileList = [file];
}

function handleFileRemove() {
  uploadDialog.fileList = [];
}

async function submitUpload() {
  const name = uploadDialog.name.trim();
  if (!name) {
    ElMessage.warning("请填写作业名称");
    return;
  }
  const raw = uploadDialog.fileList[0]?.raw;
  if (!raw) {
    ElMessage.warning("请选择名单文件");
    return;
  }
  const body = new FormData();
  body.append("name", name);
  body.append("file", raw, raw.name);

  uploadDialog.loading = true;
  try {
    const response = await VerifyAPI.createJob(body);
    const job = response.data.data;
    ElMessage.success(`已导入 ${job?.total_rows ?? 0} 行并完成判定`);
    uploadDialog.visible = false;
    uploadDialog.fileList = [];
    await getData();
    if (job) await openDetailDialog(job);
  } catch {
    // 失败信息由全局拦截器提示，保留弹窗便于重试
  } finally {
    uploadDialog.loading = false;
  }
}

// ─── 详情与行结果 ───
const detailDialog = reactive({
  visible: false,
  loading: false,
  job: null as VerifyJobDetail | null,
});

const detailItems: import("@/components/display/fa-descriptions/index.vue").DescriptionsItem[] = [
  { label: "状态", prop: "status", slot: "status" },
  { label: "总行数", prop: "total_rows" },
  { label: "已判定", prop: "decided_rows" },
  { label: "数据来源", prop: "data_source" },
  { label: "数据集版本", prop: "dataset_version" },
  { label: "数据版本", prop: "data_version" },
  { label: "规则版本", prop: "rule_version" },
  { label: "运行模式", prop: "run_mode" },
  { label: "耗时", prop: "elapsed_ms", slot: "elapsed_ms" },
  { label: "完成时间", prop: "finished_at" },
  { label: "创建时间", prop: "created_time" },
];

const rowFilter = reactive<{ verdict: VerifyVerdict | ""; reason_code: string }>({
  verdict: "",
  reason_code: "",
});

const rows = reactive({
  loading: false,
  error: null as { code: string; message: string } | null,
  items: [] as VerifyRow[],
  pagination: { current: 1, size: 10, total: 0 },
});

const rowColumns = resolveStatusColumns((): ColumnOption<VerifyRow>[] => [
  { prop: "row_no", label: "行号", width: 70 },
  { prop: "raw_name", label: "原始名称", minWidth: 200, showOverflowTooltip: true },
  { prop: "raw_country", label: "辖区", width: 70 },
  {
    prop: "verdict",
    label: "结论",
    width: 90,
    status: {
      AUTO: { type: "success", text: "AUTO" },
      MULTI: { type: "warning", text: "MULTI" },
      UNABLE: { type: "info", text: "UNABLE" },
    },
  },
  { prop: "reason_code", label: "原因码", width: 180, showOverflowTooltip: true },
  {
    prop: "score",
    label: "相似度",
    width: 90,
    formatter: (row: VerifyRow) => (row.score == null ? "—" : row.score.toFixed(4)),
  },
  { prop: "matched_name", label: "匹配名称", minWidth: 200, showOverflowTooltip: true },
  { prop: "matched_jurisdiction", label: "匹配辖区", width: 90 },
  { prop: "lei", label: "LEI", width: 180, showOverflowTooltip: true },
])();

async function openDetailDialog(job: VerifyJob) {
  if (!job.id) return;
  detailDialog.job = null;
  detailDialog.visible = true;
  detailDialog.loading = true;
  rowFilter.verdict = "";
  rowFilter.reason_code = "";
  rows.items = [];
  rows.pagination = { current: 1, size: 10, total: 0 };
  try {
    const response = await VerifyAPI.getJobDetail(job.id);
    detailDialog.job = response.data.data ?? null;
    await loadRows();
  } catch {
    // 错误由全局拦截器提示
  } finally {
    detailDialog.loading = false;
  }
}

async function loadRows() {
  const jobId = detailDialog.job?.id;
  if (!jobId) return;
  rows.loading = true;
  rows.error = null;
  try {
    const response = await VerifyAPI.getRowList({
      job_id: jobId,
      page_no: rows.pagination.current,
      page_size: rows.pagination.size,
      verdict: rowFilter.verdict || undefined,
      reason_code: rowFilter.reason_code || undefined,
    });
    rows.items = response.data.data?.items ?? [];
    rows.pagination.total = response.data.data?.total ?? 0;
  } catch (e) {
    rows.error = {
      code: "ROW_LIST_FAILED",
      message: e instanceof Error ? e.message : "行结果加载失败",
    };
  } finally {
    rows.loading = false;
  }
}

async function onRowFilterChange() {
  rows.pagination.current = 1;
  await loadRows();
}

async function handleRowPageChange(page: number) {
  rows.pagination.current = page;
  await loadRows();
}
</script>
