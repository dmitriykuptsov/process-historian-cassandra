<template>
  <div class="modal-mask">
    <OkModal
      v-if="showError"
      v-bind:message="errorMessage"
      v-bind:header="errorHeader"
      v-on:confirm="hideErrorMessage"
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
              v-model="selectedTag"
              disabled
            />
          </div>
          <div class="form-group">
            <label>Filer name</label>
            <input
              type="text"
              class="form-control form-control-lg"
              v-model="selectedName"
              disabled
            />
          </div>
          <div class="form-group">
            <label>Threshold</label>
            <input
              type="text"
              class="form-control form-control-lg"
              v-model="selectedThreshold"
            />
          </div>
          </div>
          <div class="dialog-actions">
            <button type="button" @click="save" class="btn btn-marine btn-lg">
              Update filter
            </button>
            <button type="button" @click="cancel" class="btn btn-marine btn-lg">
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

export default {
  name: "EditFilter",
  props: ["tag", "name", "type", "threshold"],
  data() {
    return {
      showError: false,
      errorHeader: "Error",
      errorMessage: "",
      showSpinner: false,
      selectedTag: this.tag,
      selectedName: this.name,
      selectedType: this.type,
      selectedThreshold: this.threshold
    };
  },
  methods: {
    hideErrorMessage() {
        this.showError = false;
    },
    save(e) {
      this.showSpinner = true;
      const token = sessionStorage.getItem("token");
      const headers = {
        "Content-Type": "application/json",
        Authorization: "Bearer " + token,
      };
      var url = this.$BASE_URL + "/api/add_or_update_sensor_alerts_filter/";
      axios
        .post(url, { 
            tag: this.tag, 
            filter: this.selectedType,
            value: this.selectedThreshold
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
  },
  components: {
    Spinner,
    OkModal
  }
};
</script>
