<template>
  <div class="modal-mask">
    <OkModal
      v-if="showError"
      v-bind:message="errorMessage"
      v-bind:header="errorHeader"
      v-on:confirm="hideErrorMessage"
    />
    <EditFilter
      v-if="showEditFilter"
      v-bind:tag="tag"
      v-bind:type="selectedType"
      v-bind:name="selectedNmae"
      v-bind:threshold="threshold"
      v-on:save="hideEditFilter"
      v-on:cancel="hideEditFilter"
    />
    <AddFilter
      v-if="showAddFilter"
      v-bind:tag="tag"
      v-on:save="hideEditFilter"
      v-on:cancel="hideEditFilter"
    />
    <Spinner v-if="showSpinner" />
    <div class="modal-window">
      <div class="header">Editing of existing tag</div>
      <div class="body">
        <form class="dialog-form">
          <div class="dialog-fields">
          <div class="form-group">
            <label>Tag name</label>
            <input
              type="text"
              class="form-control form-control-lg"
              v-model="sensor.tag"
              disabled
            />
          </div>
          <div class="form-group">
            <label>Tag description</label>
            <input
              type="text"
              class="form-control form-control-lg"
              v-model="sensor.description"
            />
          </div>
          <div class="form-group">
            <label>Tag unit</label>
            <input
              type="text"
              class="form-control form-control-lg"
              v-model="sensor.unit"
            />
          </div>
          <div class="form-group">
            <label>Master secret</label>
            <input
              type="text"
              class="form-control form-control-lg"
              v-model="sensor.secret"
            />
          </div>
          <div class="form-group">
            <label>Is public</label>
            <select
              class="form-select"
              v-model="sensor.is_public"
              aria-label="Public"
            >
              <option
                value="1"
              >
                True
              </option>
              <option
                value="0"
              >
                False
              </option>
            </select>
          </div>
          <div class="form-group">
            <label>Attribute to add</label>
            <input
              type="text"
              class="form-control form-control-lg"
              v-model="attribute"
            />
            <button type="button" class="btn btn-danger" @click="addAttribute">Add attribute</button>
          </div>
          <div class="form-group">
            <label>Added attributes</label><br/>
            <span v-for="a in sensor.attributes" v-bind:key="a" class="badge rounded-pill bg-danger">
                {{a}} <a href="#" @click="removeAttribute(e, a)">X</a>
            </span>
          </div>
          <div class="form-group">
            <button class="btn btn-danger" @click="addFilter($event, sensor.tag)">Add filter</button>
            <br/>
            <label>Added filters</label><br/>
            <div class="filter-table-wrap"><table class="table table-striped">
              <thead>
                <tr>
                  <th>Filter type</th>
                  <th>Filter threshold</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="f in sensor.filters" v-bind:key="f.filter_name">
                  <td>{{f.filter_name}} </td>
                  <td>{{f.value}} </td>
                  <td>
                    <button class="btn btn-primary" @click="editFilter($event, sensor.tag, f.filter_name, f.filter, f.value)">Edit</button>
                    &nbsp;&nbsp;&nbsp;
                    <button class="btn btn-danger" @click="deleteFilter($event, sensor.tag, f.filter)">Delete</button>
                  </td>
                </tr>
              </tbody>
            </table></div>
          </div>
          </div>
          <div class="dialog-actions">
            <button type="button" @click="save" class="btn btn-dark btn-lg save">
              Update tag
            </button>
            <button type="button" @click="cancel" class="btn btn-dark btn-lg close">
              Cancel
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script>
import axios from "axios";
import Spinner from "../components/Spinner.vue";
import OkModal from "../components/OkModal.vue";
import EditFilter from "../components/EditFilter.vue";
import AddFilter from "../components/AddFilter.vue";

export default {
  name: "EditTag",
  props: ["tag"],
  data() {
    return {
      secret: null,
      description: null,
      public_read: false,
      attributes: [],
      attribute: null,
      showError: false,
      selectedType: null,
      threshold: 0.0,
      selectedNmae: null,
      showAddFilter: false,
      showEditFilter: false,
      errorHeader: "Error",
      errorMessage: "",
      showSpinner: false,
      selectedTag: "",
      sensor: {}
    };
  },
  methods: {
    editFilter(e, tag, filter_name, type, value) {
      this.selectedTag = tag
      this.selectedNmae = filter_name
      this.selectedType = type
      this.threshold = value
      this.showEditFilter = true;
      e.preventDefault()
    },
    addFilter(e, tag) {
      this.selectedTag = tag
      this.showAddFilter = true;
      e.preventDefault()
    },
    hideEditFilter() {
      this.showAddFilter = false;
      this.showEditFilter = false;
      this.getSensor()
    },
    hideErrorMessage() {
        this.showError = false;
    },
    addAttribute(e) {
        if (this.attribute != null || this.attribute != "") {
            this.sensor.attributes.push(this.attribute);    
        }
        this.attribute = ""
        e.preventDefault();
    },
    removeAttribute(e, a) {
        var n = []
        for (var i = 0; i < this.sensor.attributes.length; i++) {
            if (a != this.sensor.attributes[i]) {
                n.push(this.sensor.attributes[i])
            }
        }
        this.sensor.attributes = n;
        e.preventDefault();
    },
    deleteFilter(e, tag, type) {
      this.showSpinner = true;
      const token = sessionStorage.getItem("token");
      const headers = {
        "Content-Type": "application/json",
        Authorization: "Bearer " + token,
      };
      const url = this.$BASE_URL + "/api/delete_sensor_alerts_filter/";
      axios.post(url, {
          tag: tag,
          filter: type
        }, { headers }).then((response) => {
        if (!response.data.auth_fail) {
          this.getSensor(tag)
          this.showSpinner = false;
        }
      });
      e.preventDefault()
    },
    getSensor() {
      this.showSpinner = true;
      const token = sessionStorage.getItem("token");
      const headers = {
        "Content-Type": "application/json",
        Authorization: "Bearer " + token,
      };
      const url = this.$BASE_URL + "/api/get_sensor_own/";
      axios.post(url, {
          tag: this.tag
        }, { headers }).then((response) => {
        if (!response.data.auth_fail) {
          this.sensor = response.data.result;
          if (this.sensor.is_public) {
            this.sensor.is_public = "1"
          } else {
            this.sensor.is_public = "0"
          }
          this.showSpinner = false;
        }
      });
    },
    save(e) {
      this.showSpinner = true;
      const token = sessionStorage.getItem("token");
      const headers = {
        "Content-Type": "application/json",
        Authorization: "Bearer " + token,
      };
      var url = this.$BASE_URL + "/api/update_sensor/";
      axios
        .post(url, { 
            tag: this.sensor.tag, 
            description: this.sensor.description,  
            is_public_read: this.sensor.is_public,
            secret: this.sensor.secret,
            unit: this.sensor.unit,
            attributes: this.sensor.attributes
        }, { headers })
        .then((response) => {
          this.showSpinner = false;
          if (response.data.result) {
            this.$emit("save", {});
            e.preventDefault();
          } else {
            this.showError = true;
            this.errorMessage = response.data.reason
            e.preventDefault();
          }
        });
        e.preventDefault();
    },
    cancel(e) {
      this.$emit("cancel", {});
      e.preventDefault();
    }
  },
  mounted() {
    this.getSensor(this.tag)
  },
  components: {
    Spinner,
    OkModal,
    EditFilter,
    AddFilter
  }
};
</script>

<style scoped>
.modal-mask { position: fixed; z-index: 9998; inset: 0; display: flex; align-items: center; justify-content: center; padding: 16px; overflow-y: auto; background: rgba(12, 29, 32, .55); }
.modal-window { position: relative; display: flex; flex-direction: column; width: min(100%, 620px); height: min(860px, calc(100vh - 32px)); max-height: calc(100vh - 32px); min-height: 0; margin: 0; overflow: hidden; border: 1px solid var(--line); border-radius: 14px; background: var(--paper); box-shadow: var(--shadow); }
.header { flex: 0 0 auto; height: auto; padding: 14px 20px; background: var(--marine); color: var(--paper); text-align: left; font-size: 15px; font-weight: 750; }
.body { display: flex; flex: 1; min-height: 0; overflow: hidden; color: var(--ink); text-align: left; }
.dialog-form { display: flex; flex: 1; flex-direction: column; width: 100% !important; height: auto !important; min-height: 0; margin: 0; padding: 0 !important; overflow: hidden; border: 0; border-radius: 0 !important; background: var(--paper) !important; box-shadow: none !important; }
.dialog-fields { flex: 1; min-height: 0; overflow-y: auto; padding: 18px 20px 4px; }
.dialog-fields .form-group { margin-bottom: 13px; }
.filter-table-wrap { max-width: 100%; overflow-x: auto; }
.dialog-actions { display: grid; flex: 0 0 auto; grid-template-columns: 1fr 1fr; gap: 10px; padding: 14px 20px 18px; border-top: 1px solid var(--line); background: var(--paper); }
.dialog-actions .btn { position: static !important; width: 100%; min-width: 0; margin: 0; white-space: normal; }
@media (max-width: 480px) {
  .modal-mask { align-items: flex-end; padding: 8px; }
  .modal-window { width: 100%; height: calc(100vh - 16px); max-height: calc(100vh - 16px); }
  .dialog-fields { padding: 15px 15px 4px; }
  .dialog-actions { padding: 12px 15px 15px; }
}
</style>
