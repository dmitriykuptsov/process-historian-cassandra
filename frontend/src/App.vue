<template>
  <div class="main">
    <div v-if="isAuthenticated">
      <header>
        <div class="title brand-lockup">
          <span class="brand-mark" aria-hidden="true">PH</span><span><strong>Process<span class="brand-accent">Historian</span></strong><small>Time-series analytics</small></span>
        </div>
        <EditUser
          v-if="showEditUser"
          v-on:save="hideEditUser"
          v-on:cancel="hideEditUser"
        />
        <nav class="menu_container" aria-label="Main navigation">
          <div class="menu">
            <div id="nav">
              <router-link to="/sensors" class="nav-btn" @click="setActive('sensors')" :class="menuItemsActive['sensors'] ? 'selected-menu-item' : ''">Sensors</router-link>
              <router-link to="/data" class="nav-btn" @click="setActive('data')" :class="menuItemsActive['data'] ? 'selected-menu-item' : ''">Data explorer</router-link>
              <router-link to="/analytics" class="nav-btn" @click="setActive('analytics')" :class="menuItemsActive['analytics'] ? 'selected-menu-item' : ''">Analytics</router-link>
              <button type="button" @click="callEditUser()">Edit user</button>
              <button id="exit-btn" type="button" @click="logout()">Logout</button>
            </div>
          </div>
        </nav>
      </header>
      <router-view></router-view>
    </div>
    <div v-if="!isAuthenticated">
      <img class="strangebit" src="@/assets/distributed-database.png" alt="Process Historian database icon" />
      <Login />
      
      <div class="demo" id="demo">
        <section class="panel demo-example">
        <p class="section-title">Start collecting measurements</p>
        <pre><code>
        import os
        from datetime import datetime, UTC
        import random
        from client import PHClient

        # Python client usage example
        client = PHClient("http://localhost:8080")
        client.open(os.environ["PH_USERNAME"], os.environ["PH_PASSWORD"])
        data = []
        # Add data points
        current_datetime = datetime.now(UTC)
        value = random.randint(0, 100)
        data.append({
          "timestamp": current_datetime.timestamp() * 1000,
          "value": value
        })
        # Store the data in the cloud
        client.add_data_batch("demo_temperature_tag", data, os.environ["PH_SENSOR_SECRET"])

        </code></pre>
        </section>
        <p class="demo_title">
          Demo temperature reading from the internal sensor of NanoPi R2S
          Tag: demo_temperature_tag, start time: {{format_date(start)}}, end time: {{format_date(end)}} UTC
        </p>
        <!-- p class="demo_title" style="font-weight: bold;">
          Summary statistics: Mean={{Math.round(mean*10)/10}}, max={{Math.round(max*10)/10}}, min={{Math.round(min*10)/10}}
        </p-->
        
        <section v-if="chartData.length > 1" class="panel">
          <ChartCanvas :rows="chartData" title="Temperature sensor · live readings" y-label="Temperature, °C" />
        </section>
        
        <div v-if="chartData.length <= 1">
          <p class="empty-state">No demo readings are available right now.</p>
        </div>
        <section class="panel summary-panel">
          <p class="summary_title" style="font-weight: bold;">
            Last alerts
          </p>
          <span v-for="a in alerts" v-bind:key="a" class="badge rounded-pill bg-danger">
            Time: {{ format_date(new Date(a.timestamp)) }} Type: {{a.type}} Critical value: {{a.comment}}
          </span>
        </section>
        <section class="panel summary-panel">
          <p class="summary_title" style="font-weight: bold;">
            Summary statistics
          </p>
          <table class="table table-striped">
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
        <p class="demo_title">
          CPU usage of NanoPi R2S
        </p>
        <section v-if="chartDataCpu.length > 1" class="panel">
          <ChartCanvas :rows="chartDataCpu" title="CPU usage" y-label="CPU, %" />
        </section>
        <p class="demo_title">
          Ambient temperature, humidity, pressure
        </p>
        <section v-if="chartDataTemp.length > 1" class="panel">
          <ChartCanvas :rows="chartDataTemp" title="Ambient temperature" y-label="Temperature, °C" />
        </section>
        <section v-if="chartDataHumidity.length > 1" class="panel">
          <ChartCanvas :rows="chartDataHumidity" title="Ambient humidity" y-label="Humidity, %" />
        </section>
        <section v-if="chartDataPressure.length > 1" class="panel">
          <ChartCanvas :rows="chartDataPressure" title="Ambient pressure" y-label="Pressure, hPa" />
        </section>
      </div>
      <div class="public-footer">
        <span>Powered by StrangeBit</span>
        <a class="github-link" href="https://github.com/dmitriykuptsov/process-historian-cassandra" target="_blank" rel="noopener noreferrer"><img src="@/assets/github.png" alt="" />Project on GitHub</a>
      </div>
    </div>
  </div>
</template>

<script>
import axios from "axios";
import Login from "@/views/Login.vue";
import ChartCanvas from "@/components/ChartCanvas.vue";
import EditUser from "./components/EditUser.vue";

export default {
  name: "App",
  data() {
    return {
      isAuthenticated: false,
      loaded: false,
      menuItemsActive: {},
      showEditUser: false,
      data: [],
      alerts: [],
      min: 0,
      max: 0,
      sum: 0,
      mean: 0,
      std: 0,
      n: 0,
      start: Date(),
      end: Date(),
      chartData: [],
      chartDataTemp: [['Date', 'Value']],
      chartDataPressure: [['Date', 'Value']],
      chartDataHumidity: [['Date', 'Value']],
      chartDataCpu: [['Date', 'Value']],
    };
  },
  methods: {
    callEditUser() {
      this.showEditUser = true;
    },
    hideEditUser() {
      this.showEditUser = false;
    },
    checkAuth() {
      const token = sessionStorage.getItem("token");
      const headers = {
        "Content-Type": "application/json",
        Authorization: "Bearer " + token,
      };
      const url = this.$BASE_URL + "/auth/validate_token/";
      axios.post(url, {}, { headers }).then((response) => {
        this.loaded = true;
        if (response.data.valid) {
          this.isAuthenticated = true;
        } else {
          this.isAuthenticated = false;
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
    getLastAlerts() {
      //
      var start = new Date();
      var end = new Date()
      start.setHours(start.getHours() - 6);
      this.start = start;
      this.end = end;

      const data = {tag: "demo_temperature_tag", start: this.format_date(start), end: this.format_date(end)}
      const headers = {
        "Content-Type": "application/json"
      };
      axios
        .post(this.$BASE_URL + "/api/get_alerts_public/", data, { headers })
        .then((response) => {
            if (response.data.result.length >= 1) {
              this.alerts = [response.data.result[response.data.result.length - 1]];
            }
        });
    },
    getDemoTagData() {
      var start = new Date();
      var end = new Date()
      start.setHours(start.getHours() - 6);
      this.start = start;
      this.end = end;
      const data = {tag: "demo_temperature_tag", start: this.format_date(start), end: this.format_date(end)}
      const headers = {
        "Content-Type": "application/json"
      };
      axios
        .post(this.$BASE_URL + "/api/get_data_raw_public/", data, { headers })
        .then((response) => {
            this.data = response.data.result;
            this.chartData = [['Date', 'Value']];
            this.sum = 0;
            this.mean = 0;
            this.min = 1000000;
            this.max = -1000000;
            this.n = 0
            this.std = 0
            
            for (var i = 0; i < this.data.length; i++) {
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

            this.mean = this.sum / this.n;

            for (i = 0; i < this.data.length; i++) {
              this.std += (this.data[i]["value"] - this.mean) * (this.data[i]["value"] - this.mean)
            }
            this.std = this.std / this.n
            this.std = Math.sqrt(this.std)
        });
    },
    getDemoTagDataCpu() {
      var start = new Date();
      var end = new Date()
      start.setHours(start.getHours() - 6);
      this.start = start;
      this.end = end;
      const data = {tag: "cpu_sensor_nano_pi_r2s", start: this.format_date(start), end: this.format_date(end)}
      const headers = {
        "Content-Type": "application/json"
      };
      axios
        .post(this.$BASE_URL + "/api/get_data_raw_public/", data, { headers })
        .then((response) => {
            this.data = response.data.result;
            this.chartDataCpu = [['Date', 'Value']];
            
            for (var i = 0; i < this.data.length; i++) {
              this.chartDataCpu.push([new Date(this.data[i]["timestamp"] * 1000), this.data[i]["value"]]);
            }
        });
    },
    getDemoTagDataPressure() {
      var start = new Date();
      var end = new Date()
      start.setHours(start.getHours() - 6);
      this.start = start;
      this.end = end;
      const data = {tag: "ambient_pressure_tag", start: this.format_date(start), end: this.format_date(end)}
      const headers = {
        "Content-Type": "application/json"
      };
      axios
        .post(this.$BASE_URL + "/api/get_data_raw_public/", data, { headers })
        .then((response) => {
            this.data = response.data.result;
            this.chartDataPressure = [['Date', 'Value']];
            
            for (var i = 0; i < this.data.length; i++) {
              this.chartDataPressure.push([new Date(this.data[i]["timestamp"] * 1000), this.data[i]["value"]]);
            }
        });
    },
    getDemoTagDataHumidity() {
      var start = new Date();
      var end = new Date()
      start.setHours(start.getHours() - 6);
      this.start = start;
      this.end = end;
      const data = {tag: "ambient_humidity_tag", start: this.format_date(start), end: this.format_date(end)}
      const headers = {
        "Content-Type": "application/json"
      };
      axios
        .post(this.$BASE_URL + "/api/get_data_raw_public/", data, { headers })
        .then((response) => {
            this.data = response.data.result;
            this.chartDataHumidity = [['Date', 'Value']];
            
            for (var i = 0; i < this.data.length; i++) {
              this.chartDataHumidity.push([new Date(this.data[i]["timestamp"] * 1000), this.data[i]["value"]]);
            }
        });
    },
    getDemoTagDataTemp() {
      var start = new Date();
      var end = new Date()
      start.setHours(start.getHours() - 6);
      this.start = start;
      this.end = end;
      const data = {tag: "ambient_temperature_tag", start: this.format_date(start), end: this.format_date(end)}
      const headers = {
        "Content-Type": "application/json"
      };
      axios
        .post(this.$BASE_URL + "/api/get_data_raw_public/", data, { headers })
        .then((response) => {
            this.data = response.data.result;
            this.chartDataTemp = [['Date', 'Value']];
            
            for (var i = 0; i < this.data.length; i++) {
              this.chartDataTemp.push([new Date(this.data[i]["timestamp"] * 1000), this.data[i]["value"]]);
            }
        });
    },
    logout() {
      sessionStorage.setItem("token", null);
      this.isAuthenticated = false;
      this.$router.push("/");
      this.initializeSelectedMenu();
    },
    pollAuthData() {
      this.polling = setInterval(() => {
        this.checkAuth();
      }, 60000);
    },
    pollDemoTagData() {
      this.polling = setInterval(() => {
        this.getDemoTagData();
        this.getDemoTagDataCpu();
        this.getLastAlerts();
        this.getDemoTagDataTemp();
        this.getDemoTagDataHumidity();
        this.getDemoTagDataPressure();
      }, 10000);
    },
    setActive(item) {
      this.menuItemsActive["sensors"] = false;
      this.menuItemsActive["data"] = false;
      this.menuItemsActive["analytics"] = false;
      this.menuItemsActive[item] = true;
    },
    initializeSelectedMenu() {
      const route = this.$route.path;
      this.menuItemsActive["sensors"] = route === "/sensors" || route === "/";
      this.menuItemsActive["data"] = route === "/data";
      this.menuItemsActive["analytics"] = route === "/analytics";
    },
  },
  mounted() {
    this.getDemoTagData();
    this.getLastAlerts();
    this.getDemoTagDataTemp();
    this.getDemoTagDataHumidity();
    this.getDemoTagDataPressure();
    this.checkAuth();
    this.pollAuthData();
    this.pollDemoTagData();
    this.getDemoTagDataCpu();
    if (this.$route.path === "/") this.$router.replace("/sensors");
    this.initializeSelectedMenu();
  },
  components: {
    Login,
    ChartCanvas,
    EditUser,
  },
};
</script>

<style scoped>
.main { min-height: 100vh; }
</style>
