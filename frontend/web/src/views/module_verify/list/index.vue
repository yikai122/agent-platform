<!-- 名单核验演示：首页说明 + 单条提交 + 运行列表 + 结果/轨迹/人工改判 -->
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

    <!-- 演示首页：说明问题、数据、基线、Agent、评测与边界，并引导提交 -->
    <template #subheader>
      <section class="verify-home">
        <div class="verify-home__head">
          <h2 class="verify-home__title">{{ $t("verify.title") }}</h2>
          <p class="verify-home__guide">{{ $t("verify.home.guide") }}</p>
        </div>
        <ul class="verify-home__list">
          <li>{{ $t("verify.home.problem") }}</li>
          <li>{{ $t("verify.home.data") }}</li>
          <li>{{ $t("verify.home.baseline") }}</li>
          <li>{{ $t("verify.home.agent") }}</li>
          <li>{{ $t("verify.home.evaluation") }}</li>
          <li>{{ $t("verify.home.boundary") }}</li>
        </ul>
        <div class="verify-home__actions">
          <ElButton
            v-hasPerm="['module_verify:job:create']"
            type="primary"
            @click="openSubmitDialog"
          >
            <ElIcon><FaSvgIcon icon="ri:play-line" /></ElIcon>
            {{ $t("verify.action.submit") }}
          </ElButton>
          <ElButton v-hasPerm="['module_verify:evaluation:query']" @click="openEvaluationDialog">
            {{ $t("verify.action.evaluation") }}
          </ElButton>
        </div>
        <ElAlert
          v-if="!canCreate"
          type="warning"
          show-icon
          :closable="false"
          :title="$t('verify.permission.noCreate')"
        />
      </section>
    </template>

    <template #header-left>
      <ElButton v-hasPerm="['module_verify:job:create']" type="primary" @click="openSubmitDialog">
        <ElIcon><FaSvgIcon icon="ri:add-line" /></ElIcon>
        {{ $t("verify.action.submit") }}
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
          :title="$t('verify.empty.list')"
          :description="$t('verify.empty.listGuide')"
        />
      </template>
      <template #mobile-card="{ row }">
        <div class="flex items-start justify-between gap-2">
          <div class="min-w-0">
            <div class="text-sm font-medium truncate">{{ row.input?.name ?? "—" }}</div>
            <div class="mt-0.5 text-xs text-g-600 break-all">{{ row.run_id }}</div>
          </div>
          <FaStatusTag
            :type="statusMeta(row.status).type"
            :label="tr(statusMeta(row.status).labelKey)"
          />
        </div>
        <div class="grid grid-cols-2 gap-x-3 gap-y-1.5 mt-3 text-xs text-g-600">
          <span
            >{{ $t("verify.field.verdict") }}：{{
              currentVerdict(row) ?? tr("verify.verdict.unknown")
            }}</span
          >
          <span
            >{{ $t("verify.field.reason") }}：{{
              row.result?.final?.reason_code ?? row.error?.code ?? "—"
            }}</span
          >
          <span class="col-span-2">
            {{ $t("verify.field.createdTime") }}：{{ formatDateTime(row.created_time) }}
          </span>
        </div>
        <div class="mobile-card-actions">
          <ElButton link type="primary" size="small" @click="openDetail(row)">
            {{ $t("verify.action.detail") }}
          </ElButton>
          <ElButton
            v-if="row.status === 'failed'"
            v-hasPerm="['module_verify:job:create']"
            link
            type="warning"
            size="small"
            @click="retryRun(row)"
          >
            {{ $t("verify.action.retry") }}
          </ElButton>
        </div>
      </template>
    </FaTable>

    <template #dialogs>
      <!-- 提交：预置样例与单条自定义输入二选一 -->
      <FaDialog
        v-model="submitDialog.visible"
        :title="$t('verify.submit.title')"
        size="lg"
        form-mode="create"
        :confirm-text="$t('verify.submit.confirm')"
        :confirm-loading="submitDialog.loading"
        @confirm="submitRun"
        @cancel="closeSubmitDialog"
        @close="closeSubmitDialog"
      >
        <ElForm label-position="top" @submit.prevent>
          <ElFormItem :label="$t('verify.submit.sampleLabel')">
            <ElSelect
              v-model="submitDialog.sampleId"
              class="w-full"
              clearable
              :loading="samplesLoading"
              :placeholder="$t('verify.action.sample')"
            >
              <ElOption
                v-for="item in samples"
                :key="item.sample_id"
                :value="item.sample_id"
                :label="item.title"
              />
            </ElSelect>
            <div class="verify-hint">{{ $t("verify.submit.sampleHint") }}</div>
          </ElFormItem>
          <ElDivider />
          <ElFormItem :label="$t('verify.field.name')" required>
            <ElInput
              v-model="submitDialog.name"
              maxlength="255"
              clearable
              :placeholder="$t('verify.submit.namePlaceholder')"
            />
          </ElFormItem>
          <ElFormItem :label="$t('verify.field.country')">
            <ElInput
              v-model="submitDialog.country"
              maxlength="64"
              clearable
              :placeholder="$t('verify.submit.countryPlaceholder')"
            />
          </ElFormItem>
          <ElFormItem :label="$t('verify.field.lei')">
            <ElInput
              v-model="submitDialog.lei"
              maxlength="20"
              clearable
              :placeholder="$t('verify.submit.leiPlaceholder')"
            />
          </ElFormItem>
          <div class="verify-hint">{{ $t("verify.submit.customHint") }}</div>
          <ul v-if="submitDialog.errors.length" class="verify-errors">
            <li v-for="code in submitDialog.errors" :key="code">
              {{ tr(`verify.validation.${code}`) }}
            </li>
          </ul>
        </ElForm>
      </FaDialog>

      <!-- 详情：结果、轨迹与人工改判 -->
      <FaDialog
        v-model="detail.visible"
        :title="`${$t('verify.action.detail')} · ${detail.run?.input?.name ?? ''}`"
        size="xl"
        form-mode="detail"
        @close="closeDetail"
      >
        <div v-loading="detail.loading" class="flex flex-col gap-4">
          <div v-if="detail.run" class="flex flex-wrap items-center gap-2">
            <FaStatusTag
              :type="statusMeta(detail.run.status).type"
              :label="tr(statusMeta(detail.run.status).labelKey)"
            />
            <FaStatusTag
              v-if="currentVerdict(detail.run)"
              :type="verdictMeta(currentVerdict(detail.run)!).type"
              :label="tr(verdictMeta(currentVerdict(detail.run)!).labelKey)"
            />
            <span class="text-xs text-g-600 break-all">{{ detail.run.run_id }}</span>
          </div>

          <template v-if="detail.run?.error">
            <ElAlert
              type="error"
              show-icon
              :closable="false"
              :title="$t('verify.error.runFailed')"
              :description="`${detail.run.error.code} · ${detail.run.error.message}`"
            />
            <div>
              <ElButton
                v-hasPerm="['module_verify:job:create']"
                size="small"
                type="primary"
                @click="retryRun(detail.run)"
              >
                {{ $t("verify.action.retry") }}
              </ElButton>
            </div>
          </template>

          <ElTabs v-model="detailTab">
            <ElTabPane :label="$t('verify.field.result')" name="result">
              <div v-if="detail.run?.result" class="flex flex-col gap-4">
                <div class="grid gap-3 md:grid-cols-2">
                  <div class="verify-panel">
                    <div class="verify-panel__label">{{ $t("verify.field.baseline") }}</div>
                    <FaStatusTag
                      :type="verdictMeta(detail.run.result.baseline.verdict).type"
                      :label="tr(verdictMeta(detail.run.result.baseline.verdict).labelKey)"
                    />
                    <div class="verify-kv">
                      {{ $t("verify.field.reason") }}：{{ detail.run.result.baseline.reason_code }}
                    </div>
                    <div class="verify-kv">
                      {{ $t("verify.field.score") }}：{{
                        formatScore(detail.run.result.baseline.score)
                      }}
                    </div>
                  </div>
                  <div class="verify-panel">
                    <div class="verify-panel__label">{{ $t("verify.field.final") }}</div>
                    <FaStatusTag
                      :type="verdictMeta(detail.run.result.final.verdict).type"
                      :label="tr(verdictMeta(detail.run.result.final.verdict).labelKey)"
                    />
                    <div class="verify-kv">
                      {{ $t("verify.field.reason") }}：{{ detail.run.result.final.reason_code }}
                    </div>
                    <div class="verify-kv">
                      {{ $t("verify.field.score") }}：{{
                        formatScore(detail.run.result.final.score)
                      }}
                      · {{ $t("verify.field.scoreGap") }}：{{
                        formatScore(detail.run.result.final.score_gap)
                      }}
                    </div>
                    <div class="verify-kv">
                      {{ $t("verify.field.matchedName") }}：{{
                        detail.run.result.final.matched_name ?? "—"
                      }}
                    </div>
                    <div class="verify-kv">
                      {{ $t("verify.field.lei") }}：{{ detail.run.result.final.lei ?? "—" }}
                    </div>
                    <div class="verify-kv">
                      {{ $t("verify.field.candidateSource") }}：{{
                        detail.run.result.final.candidate_source ?? "—"
                      }}
                    </div>
                  </div>
                </div>

                <!-- 人工改判后：系统原判与当前生效结论同时可见 -->
                <div v-if="detail.run.current_review" class="verify-panel">
                  <div class="verify-panel__label">{{ $t("verify.review.current") }}</div>
                  <FaStatusTag
                    :type="verdictMeta(detail.run.current_review.verdict).type"
                    :label="tr(verdictMeta(detail.run.current_review.verdict).labelKey)"
                  />
                  <div class="verify-kv">
                    {{ $t("verify.review.from") }}：{{
                      tr(verdictMeta(detail.run.current_review.from_verdict).labelKey)
                    }}
                  </div>
                  <div class="verify-kv">
                    {{ $t("verify.review.reason") }}：{{ detail.run.current_review.reason }}
                  </div>
                  <div class="verify-kv">
                    {{ $t("verify.review.evidence") }}：{{
                      detail.run.current_review.evidence_refs.join(", ")
                    }}
                  </div>
                  <div class="verify-kv">
                    {{ $t("verify.review.time") }}：{{
                      formatDateTime(detail.run.current_review.created_time)
                    }}
                    · {{ $t("verify.review.operator") }}：{{
                      detail.run.current_review.operator_id
                    }}
                  </div>
                </div>

                <FaDescriptions
                  :column="2"
                  :data="resultInfo"
                  :items="resultItems"
                  label-width="120px"
                />

                <div>
                  <div class="verify-section">{{ $t("verify.field.candidates") }}</div>
                  <div v-if="!candidates.length" class="verify-hint">
                    {{ $t("verify.empty.candidates") }}
                  </div>
                  <div v-else class="overflow-x-auto">
                    <table class="verify-table">
                      <thead>
                        <tr>
                          <th>{{ $t("verify.field.lei") }}</th>
                          <th>{{ $t("verify.field.name") }}</th>
                          <th>{{ $t("verify.field.country") }}</th>
                          <th>{{ $t("verify.field.candidateSource") }}</th>
                          <th>{{ $t("verify.field.status") }}</th>
                          <th>{{ $t("verify.field.score") }}</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr v-for="item in candidates" :key="`${item.lei}-${item.source}`">
                          <td class="break-all">{{ item.lei }}</td>
                          <td>{{ item.name }}</td>
                          <td>{{ item.jurisdiction ?? "—" }}</td>
                          <td>{{ item.source }}</td>
                          <td>{{ item.status }}</td>
                          <td>{{ formatScore(item.score) }}</td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </div>

                <div>
                  <div class="verify-section">{{ $t("verify.field.versions") }}</div>
                  <div class="flex flex-wrap gap-2 text-xs">
                    <span v-for="[key, value] in versionEntries" :key="key" class="verify-chip">
                      {{ key }}：{{ value }}
                    </span>
                  </div>
                </div>
              </div>
              <div v-else class="verify-hint">{{ $t("verify.verdict.unknown") }}</div>
            </ElTabPane>

            <ElTabPane :label="$t('verify.trace.title')" name="trace">
              <div class="flex flex-col gap-3">
                <ElAlert
                  v-if="!canTrace"
                  type="warning"
                  show-icon
                  :closable="false"
                  :title="$t('verify.permission.noTrace')"
                />
                <div class="flex flex-wrap items-center gap-2">
                  <ElButton
                    v-hasPerm="['module_verify:trace:replay']"
                    size="small"
                    :loading="detail.replayLoading"
                    @click="runReplay"
                  >
                    {{ $t("verify.action.replay") }}
                  </ElButton>
                  <ElButton size="small" @click="loadTrace">{{
                    $t("verify.action.refresh")
                  }}</ElButton>
                </div>

                <div v-if="detail.replay" class="verify-panel text-xs">
                  <FaStatusTag
                    :type="detail.replay.consistent ? 'success' : 'danger'"
                    :label="replayLabel"
                  />
                  <div class="verify-kv">
                    {{ $t("verify.trace.externalCalls") }}：{{ detail.replay.external_calls }} ·
                    {{ $t("verify.trace.businessWrites") }}：{{ detail.replay.business_writes }}
                  </div>
                  <div v-if="detail.replay.reason" class="verify-kv">
                    {{ $t("verify.trace.reason") }}：{{ detail.replay.reason }}
                  </div>
                  <div v-if="detail.replay.missing?.length" class="verify-kv">
                    {{ $t("verify.trace.missing") }}：{{ detail.replay.missing.join(", ") }}
                  </div>
                  <pre v-if="detail.replay.differences" class="verify-pre">{{
                    formatJson(detail.replay.differences)
                  }}</pre>
                </div>

                <div v-if="detail.traceLoading" v-loading="true" class="h-16" />
                <div v-else-if="detail.traceError" class="text-xs">
                  {{ $t("verify.error.loadFailed") }}
                  <ElButton link type="primary" @click="loadTrace">{{
                    $t("verify.error.retry")
                  }}</ElButton>
                </div>
                <div v-else-if="!detail.trace?.steps?.length" class="verify-hint">
                  {{ $t("verify.trace.empty") }}
                </div>
                <ol v-else class="flex flex-col gap-2">
                  <li v-for="step in detail.trace.steps" :key="step.step" class="verify-panel">
                    <div class="flex flex-wrap items-center gap-2 text-xs">
                      <span class="font-medium">#{{ step.step }}</span>
                      <span>{{ step.phase }}</span>
                      <span class="text-g-600">{{ formatElapsed(step.elapsed_ms) }}</span>
                      <span class="text-g-600">{{ formatDateTime(step.created_time) }}</span>
                    </div>
                    <pre class="verify-pre">{{ formatJson(step.data) }}</pre>
                  </li>
                </ol>
              </div>
            </ElTabPane>

            <ElTabPane :label="$t('verify.review.title')" name="review">
              <div class="flex flex-col gap-4">
                <div v-if="detail.run?.current_review" class="verify-panel text-xs">
                  <div class="verify-panel__label">{{ $t("verify.review.current") }}</div>
                  <div class="verify-kv">
                    {{ $t("verify.review.revision") }}：{{ detail.run.review_revision }}
                  </div>
                  <div class="verify-kv">
                    {{ $t("verify.review.reason") }}：{{ detail.run.current_review.reason }}
                  </div>
                </div>
                <div v-else class="verify-hint">{{ $t("verify.review.none") }}</div>

                <ElForm v-if="canReview" label-position="top" @submit.prevent>
                  <ElFormItem :label="$t('verify.field.verdict')">
                    <ElSelect
                      v-model="detail.reviewDraft.verdict"
                      class="w-full"
                      clearable
                      :placeholder="$t('verify.review.verdictPlaceholder')"
                    >
                      <ElOption value="AUTO" :label="$t('verify.verdict.AUTO')" />
                      <ElOption value="MULTI" :label="$t('verify.verdict.MULTI')" />
                      <ElOption value="UNABLE" :label="$t('verify.verdict.UNABLE')" />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('verify.review.reason')">
                    <ElInput
                      v-model="detail.reviewDraft.reason"
                      maxlength="255"
                      show-word-limit
                      :placeholder="$t('verify.review.reasonPlaceholder')"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('verify.review.evidence')">
                    <ElInput
                      v-model="detail.reviewDraft.evidenceRef"
                      maxlength="255"
                      :placeholder="$t('verify.review.evidencePlaceholder')"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('verify.field.lei')">
                    <ElInput
                      v-model="detail.reviewDraft.lei"
                      maxlength="20"
                      :placeholder="$t('verify.review.leiPlaceholder')"
                    />
                  </ElFormItem>
                  <ul v-if="detail.reviewErrors.length" class="verify-errors">
                    <li v-for="code in detail.reviewErrors" :key="code">
                      {{ tr(`verify.validation.${code}`) }}
                    </li>
                  </ul>
                  <ElButton type="primary" :loading="detail.reviewSubmitting" @click="submitReview">
                    {{ $t("verify.review.submit") }}
                  </ElButton>
                </ElForm>
                <ElAlert
                  v-else
                  type="warning"
                  show-icon
                  :closable="false"
                  :title="$t('verify.permission.noReview')"
                />

                <div>
                  <div class="verify-section">{{ $t("verify.review.history") }}</div>
                  <div v-if="!detail.reviews.length" class="verify-hint">
                    {{ $t("verify.review.none") }}
                  </div>
                  <ul v-else class="flex flex-col gap-2">
                    <li v-for="item in detail.reviews" :key="item.id" class="verify-panel text-xs">
                      <div class="verify-kv">
                        {{ $t("verify.review.from") }}：{{
                          tr(verdictMeta(item.from_verdict).labelKey)
                        }}
                        →
                        {{ tr(verdictMeta(item.verdict).labelKey) }}
                      </div>
                      <div class="verify-kv">
                        {{ $t("verify.review.reason") }}：{{ item.reason }}
                      </div>
                      <div class="verify-kv">
                        {{ $t("verify.review.evidence") }}：{{ item.evidence_refs.join(", ") }}
                      </div>
                      <div class="verify-kv">
                        {{ $t("verify.review.time") }}：{{ formatDateTime(item.created_time) }} ·
                        {{ $t("verify.review.operator") }}：{{ item.operator_id }}
                      </div>
                    </li>
                  </ul>
                </div>
              </div>
            </ElTabPane>
          </ElTabs>
        </div>
      </FaDialog>

      <!-- 评测与 badcase -->
      <FaDialog
        v-model="evaluationDialog.visible"
        :title="$t('verify.evaluation.title')"
        size="lg"
        form-mode="detail"
        @close="closeEvaluationDialog"
      >
        <div class="flex flex-col gap-3">
          <ElAlert
            v-if="!canEvaluation"
            type="warning"
            show-icon
            :closable="false"
            :title="$t('verify.permission.noEvaluation')"
          />
          <div v-if="evaluationDialog.loading" v-loading="true" class="h-16" />
          <div v-else-if="evaluationDialog.error" class="text-xs">
            {{ $t("verify.error.loadFailed") }}
            <ElButton link type="primary" @click="openEvaluationDialog">{{
              $t("verify.error.retry")
            }}</ElButton>
          </div>
          <div v-else-if="!evaluationDialog.items.length" class="verify-hint">
            {{ $t("verify.evaluation.empty") }}
          </div>
          <ul v-else class="flex flex-col gap-2">
            <li
              v-for="item in evaluationDialog.items"
              :key="item.report_id"
              class="verify-panel text-xs"
            >
              <div class="flex flex-wrap items-center justify-between gap-2">
                <span class="break-all">
                  {{ $t("verify.evaluation.reportId") }}：{{ item.report_id }}
                </span>
                <ElButton link type="primary" size="small" @click="viewReport(item.report_id)">
                  {{ $t("verify.evaluation.view") }}
                </ElButton>
              </div>
              <div class="verify-kv">
                {{ $t("verify.evaluation.version") }}：{{ item.version }} ·
                {{ $t("verify.evaluation.createdTime") }}：{{ formatDateTime(item.created_time) }}
              </div>
            </li>
          </ul>
          <div v-if="evaluationDialog.reportLoading" v-loading="true" class="h-16" />
          <pre v-else-if="evaluationDialog.report" class="verify-pre">{{
            formatJson(evaluationDialog.report.report)
          }}</pre>
        </div>
      </FaDialog>
    </template>
  </FaTablePage>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import {
  formatDateTime,
  renderTableOperationCell,
  resolveStatusColumns,
  type TableOperationAction,
} from "@utils";
import { $t } from "@/locales";
import VerifyAPI, {
  type RunStatus,
  type VerifyEvaluationReport,
  type VerifyEvaluationSummary,
  type VerifyReplayReport,
  type VerifyReview,
  type VerifyRun,
  type VerifySample,
  type VerifyTrace,
  type VerifyVerdict,
} from "@/api/module_verify";
import { checkPerm } from "@/utils/checkPerm";
import type { ColumnOption } from "@/types/component";
import type { DescriptionsItem } from "@/components/display/fa-descriptions/index.vue";
import FaTable from "@/components/tables/fa-table/index.vue";
import FaDialog from "@/components/modal/fa-dialog/index.vue";
import FaDescriptions from "@/components/display/fa-descriptions/index.vue";
import {
  buildReviewPayload,
  buildRunPayload,
  formatCost,
  formatElapsed,
  formatScore,
  formatTokens,
  isTerminalStatus,
  statusMeta,
  topCandidates,
  validateReviewDraft,
  validateRunDraft,
  verdictMeta,
  type ReviewDraft,
  type RunDraft,
} from "./verify-view";
import { createPollingController } from "./use-run-polling";

defineOptions({
  // 与菜单 route_name 一致：KeepAlive 的 include/exclude 按组件 name 匹配
  name: "VerifyList",
  inheritAttrs: false,
});

/** 动态词条键（状态、结论、校验码）统一走此入口 */
const tr = (key: string): string => ($t as unknown as (key: string) => string)(key);

function formatJson(value: unknown): string {
  if (value == null) return "—";
  const text = JSON.stringify(value, null, 2);
  return text.length > 2000 ? `${text.slice(0, 2000)}…` : text;
}

// ─── 权限 ───
const canCreate = computed(() => checkPerm("module_verify:job:create"));
const canTrace = computed(() => checkPerm("module_verify:trace:query"));
const canReview = computed(() => checkPerm("module_verify:decision:create"));
const canEvaluation = computed(() => checkPerm("module_verify:evaluation:query"));

// ─── 搜索 ───
type VerifySearchForm = { status?: RunStatus };

const showSearchBar = ref(true);
const searchForm = ref<VerifySearchForm>({ status: undefined });

const searchItems = [
  {
    label: $t("verify.search.status"),
    key: "status",
    type: "select",
    props: {
      placeholder: $t("verify.search.statusPlaceholder"),
      clearable: true,
      options: (["queued", "running", "completed", "failed"] as RunStatus[]).map((value) => ({
        label: tr(`verify.status.${value}`),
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
    apiFn: VerifyAPI.listRuns,
    apiParams: { page_no: 1, page_size: 10, status: undefined },
    columnsFactory: resolveStatusColumns((): ColumnOption<VerifyRun>[] => [
      { type: "globalIndex", width: 56, label: $t("table.column.index") },
      { prop: "run_id", label: $t("verify.field.runId"), minWidth: 200, showOverflowTooltip: true },
      {
        prop: "input",
        label: $t("verify.field.name"),
        minWidth: 200,
        showOverflowTooltip: true,
        formatter: (row: VerifyRun) => row.input?.name ?? "—",
      },
      {
        prop: "country",
        label: $t("verify.field.country"),
        width: 90,
        formatter: (row: VerifyRun) => row.input?.country ?? "—",
      },
      {
        prop: "lei",
        label: $t("verify.field.lei"),
        width: 180,
        showOverflowTooltip: true,
        formatter: (row: VerifyRun) => row.input?.lei ?? "—",
      },
      {
        prop: "status",
        label: $t("verify.field.status"),
        width: 110,
        status: {
          queued: { type: "info", text: tr("verify.status.queued") },
          running: { type: "primary", text: tr("verify.status.running") },
          completed: { type: "success", text: tr("verify.status.completed") },
          failed: { type: "danger", text: tr("verify.status.failed") },
        },
      },
      {
        prop: "verdict",
        label: $t("verify.field.verdict"),
        width: 110,
        formatter: (row: VerifyRun) => currentVerdict(row) ?? tr("verify.verdict.unknown"),
      },
      {
        prop: "reason",
        label: $t("verify.field.reason"),
        minWidth: 180,
        showOverflowTooltip: true,
        formatter: (row: VerifyRun) => row.result?.final?.reason_code ?? row.error?.code ?? "—",
      },
      {
        prop: "created_time",
        label: $t("verify.field.createdTime"),
        width: 190,
        formatter: (row: VerifyRun) => formatDateTime(row.created_time),
        sortable: true,
        showOverflowTooltip: true,
      },
      {
        prop: "operation",
        label: $t("common.operation"),
        width: 170,
        fixed: "right",
        align: "center",
        formatter: (row: VerifyRun) => renderRunOperationCell(row),
      },
    ]),
  },
});

/** 当前生效结论：人工改判优先，其次最终判定 */
function currentVerdict(run: VerifyRun): VerifyVerdict | null {
  return run.current_review?.verdict ?? run.result?.final?.verdict ?? null;
}

function renderRunOperationCell(row: VerifyRun) {
  const actions: TableOperationAction[] = [
    {
      key: "detail",
      label: tr("verify.action.detail"),
      artType: "view",
      perm: "module_verify:job:query",
      run: () => void openDetail(row),
    },
  ];
  if (row.status === "failed") {
    actions.push({
      key: "retry",
      label: tr("verify.action.retry"),
      artType: "edit",
      perm: "module_verify:job:create",
      run: () => void retryRun(row),
    });
  }
  return renderTableOperationCell(actions, {
    wrapperClass: "inline-flex items-center justify-center gap-1 whitespace-nowrap",
  });
}

const handleSearch = async (params: VerifySearchForm) => {
  replaceSearchParams({ status: params.status || undefined } as Record<string, unknown>);
  await getData();
};

const onResetSearch = async () => {
  searchForm.value = { status: undefined };
  await resetSearchParams();
};

// ─── 提交 ───
const samples = ref<VerifySample[]>([]);
const samplesLoading = ref(false);

const submitDialog = reactive({
  visible: false,
  loading: false,
  sampleId: "",
  name: "",
  country: "",
  lei: "",
  errors: [] as string[],
});

async function loadSamples() {
  samplesLoading.value = true;
  try {
    const response = await VerifyAPI.listSamples();
    samples.value = response.data.data ?? [];
  } catch {
    samples.value = [];
  } finally {
    samplesLoading.value = false;
  }
}

function openSubmitDialog() {
  submitDialog.errors = [];
  submitDialog.visible = true;
  if (!samples.value.length) void loadSamples();
}

function closeSubmitDialog() {
  if (submitDialog.loading) return;
  submitDialog.visible = false;
}

function resetSubmitDraft() {
  submitDialog.sampleId = "";
  submitDialog.name = "";
  submitDialog.country = "";
  submitDialog.lei = "";
  submitDialog.errors = [];
}

async function submitRun() {
  const draft: RunDraft = {
    sampleId: submitDialog.sampleId,
    name: submitDialog.name,
    country: submitDialog.country,
    lei: submitDialog.lei,
  };
  const errors = validateRunDraft(draft);
  const payload = buildRunPayload(draft);
  submitDialog.errors = errors;
  if (errors.length || !payload) return;

  submitDialog.loading = true;
  try {
    const response = await VerifyAPI.createRun(payload);
    const run = response.data.data;
    ElMessage.success(tr("verify.submit.success"));
    submitDialog.visible = false;
    resetSubmitDraft();
    await getData();
    if (run) await openDetail(run);
  } catch {
    // 错误由全局拦截器提示；保留已填输入便于重试
  } finally {
    submitDialog.loading = false;
  }
}

async function retryRun(row: VerifyRun) {
  try {
    const response = await VerifyAPI.retryRun(row.run_id);
    await getData();
    const run = response.data.data;
    if (run) await openDetail(run);
  } catch {
    // 错误由全局拦截器提示
  }
}

// ─── 详情 ───
const detailTab = ref<"result" | "trace" | "review">("result");

const detail = reactive({
  visible: false,
  loading: false,
  runId: "",
  run: null as VerifyRun | null,
  trace: null as VerifyTrace | null,
  traceLoading: false,
  traceError: false,
  reviews: [] as VerifyReview[],
  replay: null as VerifyReplayReport | null,
  replayLoading: false,
  reviewSubmitting: false,
  reviewErrors: [] as string[],
  reviewDraft: {
    verdict: "" as VerifyVerdict | "",
    reason: "",
    evidenceRef: "",
    lei: "",
    expectedRevision: 0,
  } as ReviewDraft,
});

const candidates = computed(() => topCandidates(detail.run?.result?.candidates ?? [], 5));

const versionEntries = computed(() =>
  Object.entries(detail.run?.versions ?? {}).map(([key, value]) => [key, String(value)] as const)
);

const resultInfo = computed(() => {
  const run = detail.run;
  const result = run?.result;
  return {
    name: run?.input?.name ?? "—",
    country: run?.input?.country ?? "—",
    lei: run?.input?.lei ?? "—",
    trace_id: run?.trace_id ?? "—",
    termination: result?.termination_reason ?? "—",
    agent_used: result ? tr(result.agent_used ? "verify.field.yes" : "verify.field.no") : "—",
    synthetic: result ? tr(result.synthetic ? "verify.field.yes" : "verify.field.no") : "—",
    model_calls: run?.usage?.model_calls ?? "—",
    tool_calls: run?.usage?.tool_calls ?? "—",
    tokens: run ? formatTokens(run.usage) : "—",
    cost: run ? formatCost(run.usage) : "—",
    elapsed: run ? formatElapsed(run.usage.elapsed_ms) : "—",
    created_time: run ? formatDateTime(run.created_time) : "—",
    finished_at: run?.finished_at ? formatDateTime(run.finished_at) : "—",
  };
});

const resultItems: DescriptionsItem[] = [
  { label: $t("verify.field.name"), prop: "name" },
  { label: $t("verify.field.country"), prop: "country" },
  { label: $t("verify.field.lei"), prop: "lei" },
  { label: $t("verify.field.traceId"), prop: "trace_id" },
  { label: $t("verify.field.termination"), prop: "termination" },
  { label: $t("verify.field.agentUsed"), prop: "agent_used" },
  { label: $t("verify.field.synthetic"), prop: "synthetic" },
  { label: $t("verify.field.modelCalls"), prop: "model_calls" },
  { label: $t("verify.field.toolCalls"), prop: "tool_calls" },
  { label: $t("verify.field.tokens"), prop: "tokens" },
  { label: $t("verify.field.cost"), prop: "cost" },
  { label: $t("verify.field.elapsed"), prop: "elapsed" },
  { label: $t("verify.field.createdTime"), prop: "created_time" },
  { label: $t("verify.field.finishedAt"), prop: "finished_at" },
];

const replayLabel = computed(() => {
  const report = detail.replay;
  if (!report) return "";
  if (!report.complete) return tr("verify.trace.incomplete");
  return report.consistent ? tr("verify.trace.consistent") : tr("verify.trace.inconsistent");
});

async function loadTrace() {
  if (!detail.runId) return;
  detail.traceLoading = true;
  detail.traceError = false;
  try {
    const response = await VerifyAPI.getTrace(detail.runId);
    detail.trace = response.data.data;
  } catch {
    detail.trace = null;
    detail.traceError = true;
  } finally {
    detail.traceLoading = false;
  }
}

async function loadReviews() {
  if (!detail.runId) return;
  try {
    const response = await VerifyAPI.listReviews(detail.runId);
    detail.reviews = response.data.data ?? [];
  } catch {
    detail.reviews = [];
  }
}

async function loadTraceAndReviews() {
  await Promise.all([loadTrace(), loadReviews()]);
}

async function openDetail(row: VerifyRun) {
  detailPolling.stop();
  detail.runId = row.run_id;
  detail.run = row;
  detail.trace = null;
  detail.traceError = false;
  detail.reviews = [];
  detail.replay = null;
  detail.reviewErrors = [];
  detail.reviewDraft = {
    verdict: "",
    reason: "",
    evidenceRef: "",
    lei: "",
    expectedRevision: row.review_revision,
  };
  detailTab.value = "result";
  detail.visible = true;
  detail.loading = true;
  try {
    const response = await VerifyAPI.getRun(row.run_id);
    detail.run = response.data.data;
    detail.reviewDraft.expectedRevision = detail.run.review_revision;
    if (isTerminalStatus(detail.run.status)) await loadTraceAndReviews();
    else detailPolling.start();
  } catch {
    // 错误由全局拦截器提示
  } finally {
    detail.loading = false;
  }
}

function closeDetail() {
  detailPolling.stop();
  detail.visible = false;
}

async function runReplay() {
  if (!detail.runId) return;
  detail.replayLoading = true;
  try {
    const response = await VerifyAPI.replayRun(detail.runId);
    detail.replay = response.data.data;
  } catch {
    detail.replay = null;
  } finally {
    detail.replayLoading = false;
  }
}

async function submitReview() {
  if (!detail.runId) return;
  const errors = validateReviewDraft(detail.reviewDraft);
  const payload = buildReviewPayload(detail.reviewDraft);
  detail.reviewErrors = errors;
  if (errors.length || !payload) return;

  detail.reviewSubmitting = true;
  try {
    await VerifyAPI.createReview(detail.runId, payload);
    const response = await VerifyAPI.getRun(detail.runId);
    detail.run = response.data.data;
    detail.reviewDraft = {
      verdict: "",
      reason: "",
      evidenceRef: "",
      lei: "",
      expectedRevision: detail.run.review_revision,
    };
    detail.reviewErrors = [];
    await loadReviews();
    await getData();
  } catch {
    // 409 等由全局拦截器提示；保留表单与已填内容便于重试
  } finally {
    detail.reviewSubmitting = false;
  }
}

// ─── 评测 ───
const evaluationDialog = reactive({
  visible: false,
  loading: false,
  error: false,
  items: [] as VerifyEvaluationSummary[],
  report: null as VerifyEvaluationReport | null,
  reportLoading: false,
});

async function openEvaluationDialog() {
  evaluationDialog.visible = true;
  evaluationDialog.loading = true;
  evaluationDialog.error = false;
  evaluationDialog.report = null;
  try {
    const response = await VerifyAPI.listEvaluations();
    evaluationDialog.items = response.data.data ?? [];
  } catch {
    evaluationDialog.items = [];
    evaluationDialog.error = true;
  } finally {
    evaluationDialog.loading = false;
  }
}

function closeEvaluationDialog() {
  evaluationDialog.visible = false;
}

async function viewReport(reportId: string) {
  evaluationDialog.reportLoading = true;
  try {
    const response = await VerifyAPI.getEvaluation(reportId);
    evaluationDialog.report = response.data.data;
  } catch {
    evaluationDialog.report = null;
  } finally {
    evaluationDialog.reportLoading = false;
  }
}

// ─── 轮询：终态停止、失活取消、激活恢复 ───
const detailPolling = createPollingController<VerifyRun>({
  intervalMs: 3000,
  fetcher: async () => (await VerifyAPI.getRun(detail.runId)).data.data,
  isTerminal: (run) => isTerminalStatus(run.status),
  onUpdate: (run) => {
    detail.run = run;
    detail.reviewDraft.expectedRevision = run.review_revision;
    if (isTerminalStatus(run.status)) void loadTraceAndReviews();
  },
  onError: () => {
    // 保留当前状态，下一间隔继续尝试
  },
});

const listPolling = createPollingController<VerifyRun[]>({
  intervalMs: 5000,
  fetcher: async () => {
    await getData();
    return data.value ?? [];
  },
  isTerminal: (runs) => runs.every((run) => isTerminalStatus(run.status)),
  onUpdate: () => {
    // 列表已由 getData 刷新
  },
  onError: () => {
    // 保留当前列表，下一间隔继续尝试
  },
});

const hasActiveRuns = computed(() =>
  (data.value ?? []).some((run) => !isTerminalStatus(run.status))
);

watch(data, () => {
  if (hasActiveRuns.value) listPolling.start();
});

onActivated(() => {
  if (hasActiveRuns.value) listPolling.start();
});

onDeactivated(() => {
  listPolling.stop();
  detailPolling.stop();
});

onBeforeUnmount(() => {
  listPolling.stop();
  detailPolling.stop();
});
</script>

<style scoped>
.verify-home {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 16px;
  background-color: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
}

.verify-home__head {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.verify-home__title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
}

.verify-home__guide {
  margin: 0;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.verify-home__list {
  display: grid;
  gap: 6px;
  padding-left: 18px;
  margin: 0;
  font-size: 13px;
  color: var(--el-text-color-regular);
}

.verify-home__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.verify-panel {
  padding: 12px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
}

.verify-panel__label {
  margin-bottom: 6px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.verify-kv {
  margin-top: 4px;
  font-size: 12px;
  color: var(--el-text-color-regular);
  overflow-wrap: anywhere;
}

.verify-section {
  margin-bottom: 8px;
  font-size: 14px;
  font-weight: 600;
}

.verify-hint {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.verify-errors {
  padding-left: 18px;
  margin: 0 0 12px;
  font-size: 12px;
  color: var(--el-color-danger);
}

.verify-chip {
  padding: 2px 8px;
  background-color: var(--el-fill-color-light);
  border-radius: 4px;
}

.verify-table {
  width: 100%;
  font-size: 12px;
  border-collapse: collapse;
}

.verify-table th,
.verify-table td {
  padding: 6px 8px;
  text-align: left;
  white-space: nowrap;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.verify-pre {
  max-height: 240px;
  padding: 8px;
  margin: 6px 0 0;
  overflow: auto;
  font-size: 12px;
  word-break: break-all;
  white-space: pre-wrap;
  background-color: var(--el-fill-color-lighter);
  border-radius: 4px;
}
</style>
