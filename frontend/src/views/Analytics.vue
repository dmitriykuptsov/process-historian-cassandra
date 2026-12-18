<template>
  <main class="main_content analytics-page">
    <div class="page-heading">
      <div>
        <span class="eyebrow">BACKGROUND ANALYSIS</span>
        <h1>Analytics</h1>
        <p>Run anomaly checks across multiple tags and review the results as they finish.</p>
      </div>
    </div>

    <section class="panel analytics-config">
      <div class="analytics-section-heading">
        <div>
          <h2>{{ editingScheduleId ? 'Edit recurring schedule' : 'Configure analysis' }}</h2>
          <p>Each selected tag is analyzed independently by a Celery background worker.</p>
        </div>
      </div>

      <form @submit.prevent="submitJob">
        <div class="analytics-config-grid">
          <div class="form-group">
            <label for="run-mode">Run mode</label>
            <select id="run-mode" v-model="runMode" class="form-select" :disabled="!!editingScheduleId">
              <option value="once">Run once</option>
              <option value="recurring">Recurring schedule</option>
            </select>
          </div>
          <div v-if="runMode === 'recurring'" class="form-group">
            <label for="schedule-name">Schedule name</label>
            <input id="schedule-name" v-model="scheduleName" type="text" maxlength="100" class="form-control" required />
          </div>
          <div class="form-group">
            <label for="analysis-type">Analysis type</label>
            <select id="analysis-type" v-model="analysisType" class="form-select" required>
              <option value="spike">Spike detection</option>
              <option value="rolling_zscore">Rolling deviation</option>
              <option value="flatline">Repeated value / flatline</option>
              <option value="bounds">Configured value bounds</option>
            </select>
            <small class="field-help">{{ analysisDescription }}</small>
          </div>
          <div v-if="runMode === 'once'" class="form-group">
            <label for="analysis-start">Start time</label>
            <input id="analysis-start" v-model="start" type="datetime-local" class="form-control" required />
          </div>
          <div v-if="runMode === 'once'" class="form-group">
            <label for="analysis-end">End time</label>
            <input id="analysis-end" v-model="end" type="datetime-local" class="form-control" required />
          </div>
          <div v-if="runMode === 'recurring'" class="form-group">
            <label for="schedule-lookback">Analyze previous</label>
            <div class="duration-control">
              <input id="schedule-lookback" v-model.number="lookbackValue" type="number" min="1" class="form-control" required />
              <select v-model="lookbackUnit" class="form-select" aria-label="Reading lookback unit">
                <option value="minutes">minutes</option>
                <option value="hours">hours</option>
                <option value="days">days</option>
              </select>
            </div>
          </div>
          <div v-if="runMode === 'recurring'" class="form-group">
            <label for="schedule-interval">Run every</label>
            <div class="duration-control">
              <input id="schedule-interval" v-model.number="intervalValue" type="number" min="1" class="form-control" required />
              <select v-model="intervalUnit" class="form-select" aria-label="Schedule interval unit">
                <option value="minutes">minutes</option>
                <option value="hours">hours</option>
                <option value="days">days</option>
              </select>
            </div>
          </div>

          <div v-if="analysisType === 'spike' || analysisType === 'rolling_zscore'" class="form-group">
            <label for="analysis-threshold">Sensitivity threshold</label>
            <input id="analysis-threshold" v-model.number="threshold" type="number" min="0.1" max="20" step="0.1" class="form-control" required />
          </div>
          <div v-if="analysisType === 'rolling_zscore'" class="form-group">
            <label for="analysis-window">Prior readings in window</label>
            <input id="analysis-window" v-model.number="windowSize" type="number" min="3" max="1000" step="1" class="form-control" required />
          </div>
          <div v-if="analysisType === 'flatline'" class="form-group">
            <label for="analysis-repeats">Minimum repeated readings</label>
            <input id="analysis-repeats" v-model.number="minRepeats" type="number" min="3" max="10000" step="1" class="form-control" required />
          </div>
          <div v-if="analysisType === 'bounds'" class="form-group">
            <label for="analysis-min">Minimum value</label>
            <input id="analysis-min" v-model="minValue" type="number" step="any" class="form-control" placeholder="Optional" />
          </div>
          <div v-if="analysisType === 'bounds'" class="form-group">
            <label for="analysis-max">Maximum value</label>
            <input id="analysis-max" v-model="maxValue" type="number" step="any" class="form-control" placeholder="Optional" />
          </div>
        </div>

        <div class="tag-picker-section">
          <div class="tag-picker-heading">
            <div>
              <label id="analysis-tags-label">Source tags</label>
              <p>Select up to 10 tags you can access. Search by tag or description.</p>
            </div>
            <span class="tag-count">{{ selectedTags.length }} selected</span>
          </div>
          <div v-if="loadingTags" class="analytics-empty">Loading available tags…</div>
          <div v-else-if="!tags.length" class="analytics-empty">No accessible tags are available for analysis.</div>
          <div v-else class="tag-picker-container">
            <input v-model="tagSearch" class="form-control tag-search" type="search" aria-label="Search tags" placeholder="Search tags…" />
            <div v-if="selectedTags.length" class="selected-tag-list" aria-label="Selected tags">
              <span v-for="tag in selectedTags" :key="tag" class="selected-tag-chip">
                {{ tag }}
                <button type="button" :aria-label="'Remove ' + tag" @click="removeSelectedTag(tag)">×</button>
              </span>
            </div>
            <p v-if="filteredTags.length" class="tag-result-count">
              Showing {{ visibleTags.length }} of {{ filteredTags.length }} matches. Refine search to find other tags.
            </p>
            <div v-if="!filteredTags.length" class="analytics-empty tag-no-results">No tags match “{{ tagSearch }}”.</div>
            <div v-else class="tag-picker" role="group" aria-labelledby="analysis-tags-label">
              <label v-for="tag in visibleTags" :key="tag.tag" class="tag-option">
                <input
                  type="checkbox"
                  :value="tag.tag"
                  v-model="selectedTags"
                  :disabled="!selectedTags.includes(tag.tag) && selectedTags.length >= 10"
                />
                <span class="tag-option-main">
                  <strong>{{ tag.tag }}</strong>
                  <small>{{ tag.description || 'No description' }}<span v-if="tag.unit"> · {{ tag.unit }}</span></small>
                </span>
                <span class="tag-access">{{ tag.access }}</span>
              </label>
            </div>
          </div>
        </div>

        <div v-if="formError" class="analytics-alert" role="alert">{{ formError }}</div>
        <div class="analytics-form-footer">
          <p v-if="runMode === 'once'">Time range must be 31 days or less. Readings are processed in UTC.</p>
          <p v-else>First run is scheduled after the selected interval. Lookback is limited to 31 days and interval to 365 days.</p>
          <div class="analytics-form-actions">
            <button v-if="editingScheduleId" type="button" class="btn btn-outline-marine" @click="cancelScheduleEdit">Cancel edit</button>
            <button type="submit" class="btn btn-marine" :disabled="submitting || !selectedTags.length || loadingTags">
              {{ submitting ? 'Saving…' : (runMode === 'recurring' ? (editingScheduleId ? 'Save schedule' : 'Create schedule') : 'Run analysis') }}
            </button>
          </div>
        </div>
      </form>
    </section>

    <section class="analytics-jobs-section">
      <div class="analytics-section-heading jobs-heading">
        <div>
          <span class="eyebrow">AUTOMATION</span>
          <h2>Recurring schedules</h2>
        </div>
        <button type="button" class="btn btn-outline-marine" @click="loadSchedules" :disabled="loadingSchedules">Refresh</button>
      </div>

      <p v-if="schedulesError" class="analytics-alert" role="alert">{{ schedulesError }}</p>
      <div v-if="loadingSchedules && !schedules.length" class="analytics-empty panel">Loading schedules…</div>
      <div v-else-if="!schedules.length" class="analytics-empty panel">No recurring schedules yet.</div>
      <article v-for="schedule in schedules" :key="schedule.id" class="panel analytics-schedule">
        <div class="job-header">
          <div class="job-title">
            <h3>{{ schedule.name }}</h3>
            <p>{{ analysisName(schedule.analysis_type) }} · {{ schedule.tags.join(', ') }}</p>
          </div>
          <span class="job-status" :class="schedule.enabled ? 'status-completed' : 'status-paused'">{{ schedule.enabled ? 'active' : 'paused' }}</span>
        </div>
        <div class="job-meta">
          <span>Analyze previous {{ formatDuration(schedule.lookback_minutes) }}</span>
          <span>Run every {{ formatDuration(schedule.interval_minutes) }}</span>
          <span v-if="schedule.enabled">Next run {{ formatDate(schedule.next_run_at) }}</span>
          <span v-if="schedule.last_run_at">Last run {{ formatDate(schedule.last_run_at) }}</span>
          <span v-else-if="!schedule.enabled">Paused</span>
        </div>
        <div class="schedule-parameters">{{ parameterSummary(schedule) }}</div>
        <div class="schedule-actions">
          <button type="button" class="btn btn-outline-marine" @click="editSchedule(schedule)">Edit</button>
          <button type="button" class="btn btn-outline-marine" @click="toggleSchedule(schedule)">{{ schedule.enabled ? 'Pause' : 'Resume' }}</button>
          <button type="button" class="btn btn-outline-red" @click="deleteSchedule(schedule)">Delete</button>
        </div>
      </article>
    </section>

    <section class="analytics-jobs-section">
      <div class="analytics-section-heading jobs-heading">
        <div>
          <span class="eyebrow">YOUR WORK</span>
          <h2>Analysis jobs</h2>
        </div>
        <button type="button" class="btn btn-outline-marine" @click="loadJobs" :disabled="loadingJobs">Refresh</button>
      </div>

      <p v-if="jobsError" class="analytics-alert" role="alert">{{ jobsError }}</p>
      <div v-if="loadingJobs && !jobs.length" class="analytics-empty panel">Loading analysis jobs…</div>
      <div v-else-if="!jobs.length" class="analytics-empty panel">No analysis jobs yet. Configure a check above to get started.</div>

      <article v-for="job in jobs" :key="job.id" class="panel analytics-job">
        <div class="job-header">
          <div class="job-title">
            <h3>{{ analysisName(job.analysis_type) }}</h3>
            <p>{{ job.tags.join(', ') }}</p>
          </div>
          <span class="job-status" :class="'status-' + job.status">{{ job.status }}</span>
        </div>
        <div class="job-meta">
          <span>{{ formatDate(job.start) }} – {{ formatDate(job.end) }}</span>
          <span>Submitted {{ formatDate(job.created_at) }}</span>
          <span v-if="job.schedule_id">Schedule #{{ job.schedule_id }}</span>
          <span>{{ parameterSummary(job) }}</span>
        </div>
        <div v-if="job.status === 'queued' || job.status === 'running'" class="job-progress">
          {{ job.status === 'queued' ? 'Waiting for an analytics worker…' : 'Processing selected time series…' }}
        </div>
        <div v-if="job.error" class="analytics-alert job-error">{{ job.error }}</div>

        <details v-if="job.results" class="job-results-details">
          <summary>Show results · {{ job.results.anomaly_count }} anomalies across {{ job.results.source_count }} sources</summary>
          <div class="job-summary">
            <div><strong>{{ job.results.source_count }}</strong><span>sources</span></div>
            <div><strong>{{ job.results.anomaly_count }}</strong><span>anomalies</span></div>
          </div>
          <div v-for="source in job.results.sources" :key="source.tag" class="source-result">
            <div class="source-result-heading">
              <div><strong>{{ source.tag }}</strong><small>{{ source.measurement_count }} readings</small></div>
              <span class="source-anomaly-count">{{ source.anomaly_count }} found</span>
            </div>
            <p v-if="source.truncated" class="truncated-note">Analysis was limited to the first 100,000 readings for this tag.</p>
            <div v-if="source.anomalies.length" class="table-responsive anomaly-table-wrap">
              <table class="table anomaly-table">
                <thead><tr><th>Time (UTC)</th><th>Value</th><th>Score</th><th>Finding</th></tr></thead>
                <tbody>
                  <tr v-for="anomaly in source.anomalies" :key="source.tag + anomaly.timestamp">
                    <td>{{ formatDate(anomaly.timestamp) }}</td>
                    <td>{{ number(anomaly.value) }}</td>
                    <td>{{ number(anomaly.score) }}</td>
                    <td>{{ anomaly.reason }}</td>
                  </tr>
                </tbody>
              </table>
              <p v-if="source.anomalies_truncated" class="more-findings">Showing the first 20 findings. {{ source.anomaly_count }} anomalies were detected for this tag.</p>
            </div>
            <p v-else class="no-anomalies">No anomalies detected for this tag.</p>
          </div>
        </details>
      </article>
    </section>
  </main>
</template>

<script>
import axios from "axios";

export default {
  name: "Analytics",
  data() {
    return {
      tags: [],
      tagSearch: "",
      selectedTags: [],
      jobs: [],
      schedules: [],
      analysisType: "spike",
      threshold: 3.5,
      windowSize: 12,
      minRepeats: 5,
      minValue: "",
      maxValue: "",
      start: "",
      end: "",
      runMode: "once",
      scheduleName: "Scheduled analysis",
      editingScheduleId: null,
      lookbackValue: 24,
      lookbackUnit: "hours",
      intervalValue: 1,
      intervalUnit: "hours",
      loadingTags: true,
      loadingJobs: false,
      loadingSchedules: false,
      submitting: false,
      formError: "",
      jobsError: "",
      schedulesError: "",
      pollTimer: null,
      jobsRequestPending: false,
      schedulesRequestPending: false,
      schedulePollTimer: null,
    };
  },
  computed: {
    filteredTags() {
      const search = this.tagSearch.trim().toLowerCase();
      if (!search) return this.tags;
      return this.tags.filter((tag) => {
        return (tag.tag + " " + tag.description + " " + tag.unit).toLowerCase().includes(search);
      });
    },
    visibleTags() {
      return this.filteredTags.slice(0, 100);
    },
    analysisDescription() {
      const descriptions = {
        spike: "Find readings that differ sharply from the tag’s overall median.",
        rolling_zscore: "Compare each reading with the preceding rolling window.",
        flatline: "Find runs of identical readings that may indicate a stalled sensor.",
        bounds: "Find readings outside the minimum and/or maximum you specify.",
      };
      return descriptions[this.analysisType];
    },
  },
  methods: {
    requestConfig() {
      return {
        headers: {
          "Content-Type": "application/json",
          Authorization: "Bearer " + sessionStorage.getItem("token"),
        },
      };
    },
    async loadTags() {
      this.loadingTags = true;
      try {
        const response = await axios.get(this.$BASE_URL + "/api/analytics/tags/", this.requestConfig());
        this.tags = (response.data.result || []).sort((first, second) => first.tag.localeCompare(second.tag));
      } catch (error) {
        this.formError = error.response && error.response.data && error.response.data.error
          ? error.response.data.error
          : "Could not load accessible tags.";
      } finally {
        this.loadingTags = false;
      }
    },
    async loadJobs() {
      if (this.jobsRequestPending) return;
      this.jobsRequestPending = true;
      this.loadingJobs = true;
      try {
        const response = await axios.get(this.$BASE_URL + "/api/analytics/jobs/", this.requestConfig());
        this.jobs = response.data.result || [];
        this.jobsError = "";
      } catch (error) {
        this.jobsError = error.response && error.response.data && error.response.data.error
          ? error.response.data.error
          : "Could not load your analysis jobs.";
      } finally {
        this.loadingJobs = false;
        this.jobsRequestPending = false;
      }
    },
    async loadSchedules() {
      if (this.schedulesRequestPending) return;
      this.schedulesRequestPending = true;
      this.loadingSchedules = true;
      try {
        const response = await axios.get(this.$BASE_URL + "/api/analytics/schedules/", this.requestConfig());
        this.schedules = response.data.result || [];
        this.schedulesError = "";
      } catch (error) {
        this.schedulesError = error.response && error.response.data && error.response.data.error
          ? error.response.data.error
          : "Could not load recurring schedules.";
      } finally {
        this.loadingSchedules = false;
        this.schedulesRequestPending = false;
      }
    },
    buildParameters() {
      if (this.analysisType === "spike") return { threshold: this.threshold };
      if (this.analysisType === "rolling_zscore") {
        return { threshold: this.threshold, window: this.windowSize };
      }
      if (this.analysisType === "flatline") return { min_repeats: this.minRepeats };
      return { min_value: this.minValue, max_value: this.maxValue };
    },
    async submitJob() {
      this.formError = "";
      if (this.runMode === "recurring") {
        await this.saveSchedule();
        return;
      }
      this.submitting = true;
      try {
        const startDate = new Date(this.start);
        const endDate = new Date(this.end);
        if (Number.isNaN(startDate.getTime()) || Number.isNaN(endDate.getTime())) {
          throw new Error("Choose a valid start and end time.");
        }
        const payload = {
          analysis_type: this.analysisType,
          tags: this.selectedTags,
          start: startDate.toISOString(),
          end: endDate.toISOString(),
          parameters: this.buildParameters(),
        };
        const response = await axios.post(
          this.$BASE_URL + "/api/analytics/jobs/",
          payload,
          this.requestConfig(),
        );
        const created = response.data.result;
        this.jobs = [created, ...this.jobs.filter((job) => job.id !== created.id)];
        this.formError = "";
        await this.loadJobs();
      } catch (error) {
        this.formError = error.response && error.response.data && error.response.data.error
          ? error.response.data.error
          : (error.message || "Could not queue the analysis job.");
      } finally {
        this.submitting = false;
      }
    },
    toMinutes(value, unit) {
      const multipliers = { minutes: 1, hours: 60, days: 1440 };
      return Number(value) * multipliers[unit];
    },
    durationFields(minutes) {
      if (minutes % 1440 === 0) return { value: minutes / 1440, unit: "days" };
      if (minutes % 60 === 0) return { value: minutes / 60, unit: "hours" };
      return { value: minutes, unit: "minutes" };
    },
    async saveSchedule() {
      this.submitting = true;
      this.formError = "";
      try {
        const payload = {
          name: this.scheduleName,
          analysis_type: this.analysisType,
          tags: this.selectedTags,
          parameters: this.buildParameters(),
          lookback_minutes: this.toMinutes(this.lookbackValue, this.lookbackUnit),
          interval_minutes: this.toMinutes(this.intervalValue, this.intervalUnit),
        };
        const url = this.$BASE_URL + "/api/analytics/schedules/";
        if (this.editingScheduleId) {
          await axios.put(url + this.editingScheduleId + "/", payload, this.requestConfig());
        } else {
          await axios.post(url, payload, this.requestConfig());
        }
        this.editingScheduleId = null;
        this.runMode = "once";
        await this.loadSchedules();
      } catch (error) {
        this.formError = error.response && error.response.data && error.response.data.error
          ? error.response.data.error
          : (error.message || "Could not save the recurring schedule.");
      } finally {
        this.submitting = false;
      }
    },
    removeSelectedTag(tag) {
      this.selectedTags = this.selectedTags.filter((selectedTag) => selectedTag !== tag);
    },
    editSchedule(schedule) {
      this.editingScheduleId = schedule.id;
      this.runMode = "recurring";
      this.scheduleName = schedule.name;
      this.analysisType = schedule.analysis_type;
      this.selectedTags = schedule.tags.slice();
      this.threshold = schedule.parameters.threshold || 3.5;
      this.windowSize = schedule.parameters.window || 12;
      this.minRepeats = schedule.parameters.min_repeats || 5;
      this.minValue = schedule.parameters.min_value === null ? "" : schedule.parameters.min_value;
      this.maxValue = schedule.parameters.max_value === null ? "" : schedule.parameters.max_value;
      const lookback = this.durationFields(schedule.lookback_minutes);
      const interval = this.durationFields(schedule.interval_minutes);
      this.lookbackValue = lookback.value;
      this.lookbackUnit = lookback.unit;
      this.intervalValue = interval.value;
      this.intervalUnit = interval.unit;
      this.formError = "";
      window.scrollTo({ top: 0, behavior: "smooth" });
    },
    cancelScheduleEdit() {
      this.editingScheduleId = null;
      this.runMode = "once";
      this.formError = "";
    },
    async toggleSchedule(schedule) {
      try {
        await axios.patch(
          this.$BASE_URL + "/api/analytics/schedules/" + schedule.id + "/",
          { enabled: !schedule.enabled },
          this.requestConfig(),
        );
        await this.loadSchedules();
      } catch (error) {
        this.schedulesError = error.response && error.response.data && error.response.data.error
          ? error.response.data.error
          : "Could not update the schedule.";
      }
    },
    async deleteSchedule(schedule) {
      if (!window.confirm("Delete the recurring schedule “" + schedule.name + "”?")) return;
      try {
        await axios.delete(
          this.$BASE_URL + "/api/analytics/schedules/" + schedule.id + "/",
          this.requestConfig(),
        );
        if (this.editingScheduleId === schedule.id) this.cancelScheduleEdit();
        await this.loadSchedules();
      } catch (error) {
        this.schedulesError = error.response && error.response.data && error.response.data.error
          ? error.response.data.error
          : "Could not delete the schedule.";
      }
    },
    analysisName(type) {
      const names = {
        spike: "Spike detection",
        rolling_zscore: "Rolling deviation",
        flatline: "Repeated value / flatline",
        bounds: "Configured value bounds",
      };
      return names[type] || type;
    },
    parameterSummary(job) {
      const parameters = job.parameters || {};
      if (job.analysis_type === "spike") return "Threshold " + parameters.threshold;
      if (job.analysis_type === "rolling_zscore") {
        return "Threshold " + parameters.threshold + " · Window " + parameters.window;
      }
      if (job.analysis_type === "flatline") return "Minimum repeats " + parameters.min_repeats;
      const bounds = [];
      if (parameters.min_value !== null) bounds.push("Min " + parameters.min_value);
      if (parameters.max_value !== null) bounds.push("Max " + parameters.max_value);
      return bounds.join(" · ");
    },
    formatDuration(minutes) {
      if (minutes % 1440 === 0) return (minutes / 1440) + (minutes === 1440 ? " day" : " days");
      if (minutes % 60 === 0) return (minutes / 60) + (minutes === 60 ? " hour" : " hours");
      return minutes + (minutes === 1 ? " minute" : " minutes");
    },
    formatDate(value) {
      if (!value) return "";
      const date = new Date(value);
      if (Number.isNaN(date.getTime())) return value;
      return date.toLocaleString(undefined, { timeZone: "UTC" }) + " UTC";
    },
    number(value) {
      return Number(value).toLocaleString(undefined, { maximumFractionDigits: 4 });
    },
    toLocalInputValue(date) {
      const pad = (value) => String(value).padStart(2, "0");
      return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
    },
  },
  mounted() {
    const end = new Date();
    const start = new Date(end.getTime() - 24 * 60 * 60 * 1000);
    this.start = this.toLocalInputValue(start);
    this.end = this.toLocalInputValue(end);
    this.loadTags();
    this.loadJobs();
    this.loadSchedules();
    this.pollTimer = window.setInterval(this.loadJobs, 5000);
    this.schedulePollTimer = window.setInterval(this.loadSchedules, 30000);
  },
  beforeUnmount() {
    if (this.pollTimer) window.clearInterval(this.pollTimer);
    if (this.schedulePollTimer) window.clearInterval(this.schedulePollTimer);
  },
};
</script>

<style scoped>
.analytics-page { max-width: 1160px; }
.analytics-config { padding: 22px; }
.analytics-section-heading { display: flex; align-items: center; justify-content: space-between; gap: 15px; margin-bottom: 19px; }
.analytics-section-heading h2 { margin: 0 0 5px; color: var(--ink); font-size: 18px; font-weight: 750; letter-spacing: -.025em; }
.analytics-section-heading p { margin: 0; color: var(--muted); font-size: 12px; }
.analytics-config-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.analytics-config-grid .form-group { min-width: 0; }
.duration-control { display: grid; grid-template-columns: minmax(0, .8fr) minmax(0, 1.2fr); gap: 7px; }
.field-help { display: block; min-height: 30px; padding-top: 6px; color: var(--muted); font-size: 11px; line-height: 1.4; }
.tag-picker-section { margin-top: 5px; }
.tag-picker-heading { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 9px; }
.tag-picker-heading label { margin-bottom: 3px; color: var(--ink); font-size: 13px; }
.tag-picker-heading p { margin: 0; color: var(--muted); font-size: 11px; }
.tag-count { padding: 5px 9px; border-radius: 999px; background: var(--yellow); color: var(--marine); font-size: 11px; font-weight: 700; white-space: nowrap; }
.tag-search { margin-bottom: 8px; }
.selected-tag-list { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 8px; }
.selected-tag-chip { display: inline-flex; max-width: 100%; align-items: center; gap: 7px; padding: 4px 6px 4px 9px; overflow-wrap: anywhere; border: 1px solid var(--line); border-radius: 999px; background: var(--yellow-light); color: var(--marine); font-size: 10px; }
.selected-tag-chip button { width: 19px; height: 19px; display: grid; flex: 0 0 auto; place-items: center; padding: 0; border: 0; border-radius: 50% !important; background: var(--marine); color: var(--paper); font-size: 14px; line-height: 1; }
.tag-result-count { margin: 0 0 7px; color: var(--muted); font-size: 10px; }
.tag-no-results { padding: 12px; border: 1px dashed var(--line); border-radius: 8px; }
.tag-picker { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); max-height: 270px; overflow: auto; border: 1px solid var(--line); border-radius: 10px; background: #fffef9; }
.tag-option { display: flex; min-width: 0; align-items: center; gap: 10px; padding: 11px 12px; margin: 0; border-bottom: 1px solid #f0ead9; cursor: pointer; }
.tag-option:nth-child(odd) { border-right: 1px solid #f0ead9; }
.tag-option input { width: 16px; height: 16px; flex: 0 0 auto; accent-color: var(--red); }
.tag-option-main { display: flex; min-width: 0; flex: 1; flex-direction: column; gap: 2px; }
.tag-option-main strong { overflow: hidden; color: var(--ink); font-size: 12px; text-overflow: ellipsis; white-space: nowrap; }
.tag-option-main small { overflow: hidden; color: var(--muted); font-size: 10px; font-weight: 400; text-overflow: ellipsis; white-space: nowrap; }
.tag-access { padding: 3px 6px; border-radius: 5px; background: var(--yellow-light); color: var(--muted); font-size: 9px; text-transform: uppercase; }
.analytics-empty { padding: 18px; color: var(--muted); font-size: 12px; text-align: center; }
.analytics-form-footer { display: flex; align-items: center; justify-content: space-between; gap: 14px; margin-top: 17px; }
.analytics-form-footer p { margin: 0; color: var(--muted); font-size: 11px; }
.analytics-form-actions { display: flex; align-items: center; gap: 8px; }
.analytics-form-actions .btn { min-width: 140px; min-height: 42px; }
.btn-outline-marine { border: 1px solid var(--marine); color: var(--marine); font-weight: 650; }
.btn-outline-marine:hover { background: var(--marine); color: var(--paper); }
.btn-outline-red { border: 1px solid var(--red); color: var(--red); font-weight: 650; }
.btn-outline-red:hover { background: var(--red); color: var(--paper); }
.analytics-alert { padding: 10px 12px; margin-top: 13px; border: 1px solid #e6c2b8; border-radius: 8px; background: var(--red-soft); color: #702631; font-size: 12px; }
.analytics-jobs-section { margin-top: 30px; }
.jobs-heading { margin-bottom: 13px; }
.jobs-heading .eyebrow { display: block; margin-bottom: 4px; }
.jobs-heading h2 { font-size: 22px; }
.analytics-job { margin-bottom: 14px; padding: 19px; }
.analytics-schedule { margin-bottom: 12px; padding: 18px 19px; }
.schedule-parameters { margin-top: 9px; color: var(--muted); font-size: 11px; }
.schedule-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; }
.schedule-actions .btn { min-width: 86px; min-height: 35px; padding: 5px 11px; font-size: 11px; }
.job-header, .job-meta, .source-result-heading { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.job-title { min-width: 0; }
.job-title h3 { margin: 0 0 4px; color: var(--ink); font-size: 15px; font-weight: 750; }
.job-title p { overflow-wrap: anywhere; margin: 0; color: var(--muted); font-size: 11px; }
.job-status { padding: 5px 9px; border-radius: 999px; background: var(--yellow); color: var(--marine); font-size: 10px; font-weight: 800; text-transform: uppercase; }
.status-completed { background: #e2edda; color: #355d32; }
.status-failed { background: var(--red-soft); color: #782c33; }
.status-running { background: #f8edc5; color: #745713; }
.status-paused { background: #f0ead9; color: #6d6551; }
.job-meta { justify-content: flex-start; flex-wrap: wrap; margin-top: 12px; color: var(--muted); font-size: 10px; }
.job-progress { padding: 11px 12px; margin-top: 13px; border-radius: 7px; background: var(--yellow-light); color: var(--marine); font-size: 12px; }
.job-error { margin-top: 12px; }
.job-results-details { margin-top: 12px; }
.job-results-details > summary { width: fit-content; color: var(--marine); font-size: 11px; font-weight: 700; cursor: pointer; }
.job-results-details[open] > summary { margin-bottom: 6px; }
.job-summary { display: flex; gap: 24px; padding: 14px 0; margin-top: 7px; border-bottom: 1px solid var(--line); }
.job-summary div { display: flex; flex-direction: column; }
.job-summary strong { color: var(--red); font-size: 20px; line-height: 1.1; }
.job-summary span { margin-top: 3px; color: var(--muted); font-size: 10px; text-transform: uppercase; }
.source-result { padding: 15px 0 4px; border-bottom: 1px solid var(--line); }
.source-result:last-child { border-bottom: 0; }
.source-result-heading strong { display: block; overflow-wrap: anywhere; color: var(--ink); font-size: 12px; }
.source-result-heading small { display: block; margin-top: 2px; color: var(--muted); font-size: 10px; }
.source-anomaly-count { color: var(--red); font-size: 11px; font-weight: 750; white-space: nowrap; }
.anomaly-table-wrap { margin-top: 10px; }
.anomaly-table { min-width: 620px; font-size: 11px; }
.anomaly-table thead th, .anomaly-table tbody td { padding: 8px; }
.truncated-note, .more-findings, .no-anomalies { margin: 9px 0 0; color: var(--muted); font-size: 10px; }
.truncated-note { color: #79590e; }

@media (max-width: 760px) {
  .analytics-config-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .tag-picker { grid-template-columns: 1fr; }
  .tag-option:nth-child(odd) { border-right: 0; }
}
@media (max-width: 520px) {
  .analytics-config { padding: 15px; }
  .analytics-config-grid { grid-template-columns: 1fr; gap: 10px; }
  .field-help { min-height: 0; }
  .analytics-form-footer { align-items: stretch; flex-direction: column; }
  .analytics-form-actions { flex-direction: column-reverse; }
  .analytics-form-actions .btn { width: 100%; }
  .analytics-job { padding: 15px; }
  .job-header, .source-result-heading { align-items: flex-start; }
  .job-meta { flex-direction: column; align-items: flex-start; gap: 4px; }
}
</style>
