<template>
  <div class="main_content">
    <div class="data">
      <div class="page-heading"><div><span class="eyebrow">ANALYTICS</span><h1>Data explorer</h1><p>Explore tag readings and their distribution.</p></div></div>
      <form class="data-options-form" @submit.prevent="showData">
          <div class="form-group">
            <label>Start time</label>
            <input
              type="datetime-local"
              class="form-control form-control-lg"
              required
              v-model="start"
            />
          </div>
          <div class="form-group">
            <label>End time</label>
            <input
              type="datetime-local"
              class="form-control form-control-lg"
              required
              v-model="end"
            />
          </div>
          <div class="form-group tag-field">
            <label>Tag name</label>
            <input
              type="text"
              class="form-control form-control-lg"
              required
              v-model="tag"
              @keyup="getSensor"
            />
            <ul v-if="sensors.length" class="tag-suggestions">
              <li 
                v-for="sensor in sensors"
                :key="sensor.tag"
              >
                <button type="button" @click="selectTag(sensor.tag)" class="tag-suggestion">{{ sensor.tag }}</button>
              </li>
            </ul>
          </div>
          
          <div class="form-group">
            <button type="submit" class="btn btn-marine btn-lg btn-block">
              Show data
            </button>
          </div>
        </form>
        <div v-if="chartData.length > 1">
          <div class="chart-grid">
            <section class="panel chart-panel">
              <ChartCanvas :rows="chartData" title="Measurements over time" y-label="Tag values" />
            </section>
            <section class="panel chart-panel">
              <ChartCanvas :rows="histogramData" kind="histogram" title="Value distribution" />
            </section>
            <section class="panel summary-panel">
            <p class="section-title">Summary statistics</p>
            <table class="table">
              <thead>
                <tr>
                  <th>Statistic</th>
                  <th>Measurement</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Number of measurements</td>
                  <td>{{n}}</td>
                </tr>
                <tr>
                  <td>Minimum value</td>
                  <td>{{Math.round(min*10)/10}}</td>
                </tr>
                <tr>
                  <td>Maximum value</td>
                  <td>{{Math.round(max*10)/10}}</td>
                </tr>
                <tr>
                  <td>Mean value</td>
                  <td>{{Math.round(mean*10)/10}}</td>
                </tr>
                <tr>
                  <td>Standard deviation</td>
                  <td>{{Math.round(std*10)/10}}</td>
                </tr>
              </tbody>
            </table>
          </section>
          </div>
        </div>
        <div v-if="chartData.length <= 1">
          <p class="empty-state">Choose a tag and time range, then show data to view measurements.</p>
        </div>
    </div>
  </div>
</template>

<script>
import axios from "axios";
import ChartCanvas from "../components/ChartCanvas.vue";
export default {
  name: "DataExplorer",
  data() {
    return {
      loaded: true,
      data: [],
      sensors: [],
      tag: "",
      start: null,
      end: null,
      min: 0,
      max: 0,
      sum: 0,
      mean: 0,
      std: 0,
      n: 0,
      chartData: [['Date', 'Measurement']],
      histogramData: [['Measurement']],
    };
  },
  methods: {
    selectTag(tag) {
      this.sensors = [];
      this.tag = tag;
    },
    getSensor() {
      const token = sessionStorage.getItem("token");
      const headers = {
        "Content-Type": "application/json",
        Authorization: "Bearer " + token,
      };
      const url = this.$BASE_URL + "/api/get_sensors_own/";
      axios.post(url, {
          tag: this.tag
        }, { headers }).then((response) => {
        if (!response.data.auth_fail) {
          if(response.data.result) {
            this.sensors = response.data.result;
          }
        }
      });
    },
    complete_number(n) {
      if (n < 10) {
        return "0" + n
      } else {
        return n;
      }
    },
    format_date(date) {
      if (!date) return;
      try {
        const year = date.getUTCFullYear();
        const month = date.getUTCMonth() + 1;
        const day = date.getUTCDate();
        const hours = date.getUTCHours();
        const minutes = date.getUTCMinutes();
        const seconds = date.getUTCSeconds();
        var fd = year + "-" + this.complete_number(month) + 
          "-" + this.complete_number(day) + " " + this.complete_number(hours) + ":" + 
          this.complete_number(minutes) + ":" + this.complete_number(seconds)
        return fd
      } catch(e) {
        return ""
      }      
    },
    showData() {
      var start = new Date(this.start);
      var end = new Date(this.end)
      const data = {tag: this.tag, start: this.format_date(start), end: this.format_date(end)}
      const token = sessionStorage.getItem("token");
      const headers = {
        "Content-Type": "application/json",
        Authorization: "Bearer " + token,
      };
      axios
        .post(this.$BASE_URL + "/api/get_data_raw/", data, { headers })
        .then((response) => {
            this.data = response.data.result;
            this.chartData = [['Date', 'Value']];
            this.histogramData = [['Measurement']],
            this.sum = 0;
            this.mean = 0;
            this.min = 1000000;
            this.max = -1000000;
            this.n = 0
            this.std = 0
            for (var i = 0; i < this.data.length; i++) {
              this.histogramData.push([this.data[i]["value"]]);
              this.chartData.push([new Date(this.data[i]["timestamp"] * 1000), this.data[i]["value"]]);
              this.sum += this.data[i]["value"]
              if (this.data[i]["value"] > this.max) {
                this.max = this.data[i]["value"]
              }
              if (this.data[i]["value"] < this.min) {
                this.min = this.data[i]["value"]
              }
              this.n += 1  
            }

            this.mean = this.n ? this.sum / this.n : 0;

            for (i = 0; i < this.data.length; i++) {
              this.std += (this.data[i]["value"] - this.mean) * (this.data[i]["value"] - this.mean)
            }
            this.std = this.n ? Math.sqrt(this.std / this.n) : 0;
            if (!this.n) {
              this.min = 0;
              this.max = 0;
            }
        });
    },
    toLocalInputValue(date) {
      const pad = (value) => String(value).padStart(2, "0");
      return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
    },
  },
  components: { ChartCanvas },
  mounted() {
    const end = new Date();
    const start = new Date(end.getTime() - 6 * 60 * 60 * 1000);
    this.start = this.toLocalInputValue(start);
    this.end = this.toLocalInputValue(end);
  },
};
</script>

<style scoped>
.data { width: 100%; }
</style>
