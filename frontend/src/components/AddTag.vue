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
      <div class="header">Adding new tag</div>
      <div class="body">
        <form class="dialog-form">
          <div class="dialog-fields">
          <div class="form-group">
            <label>Tag name</label>
            <input
              type="text"
              class="form-control form-control-lg"
              v-model="tag"
            />
          </div>
          <div class="form-group">
            <label>Tag description</label>
            <input
              type="text"
              class="form-control form-control-lg"
              v-model="description"
            />
          </div>
          <div class="form-group">
            <label>Tag unit</label>
            <input
              type="text"
              class="form-control form-control-lg"
              v-model="unit"
            />
          </div>
          <div class="form-group">
            <label>Master secret</label>
            <input
              type="text"
              class="form-control form-control-lg"
              v-model="secret"
            />
          </div>
          <div class="form-group">
            <label>Is public</label>
            <select
              class="form-select"
              v-model="public_read"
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
            <span v-for="a in attributes" v-bind:key="a" class="badge rounded-pill bg-danger">
                {{a}} <a href="#" @click="removeAttribute(e, a)">X</a>
            </span>
          </div>
          </div>
          <div class="dialog-actions">
            <button type="button" @click="save" class="btn btn-dark btn-lg save">
              Add tag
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

export default {
  name: "AddTag",
  props: [],
  data() {
    return {
      secret: null,
      description: null,
      unit: null,
      public_read: false,
      attributes: [],
      attribute: null,
      showError: false,
      errorHeader: "Error",
      errorMessage: "",
      showSpinner: false
    };
  },
  methods: {
    hideErrorMessage() {
        this.showError = false;
    },
    addAttribute(e) {
        if (this.attribute != null || this.attribute != "") {
            this.attributes.push(this.attribute);    
        }
        this.attribute = ""
        e.preventDefault();
    },
    removeAttribute(e, a) {
        var n = []
        for (var i = 0; i < this.attributes.length; i++) {
            if (a != this.attributes[i]) {
                n.push(this.attributes[i])
            }
        }
        this.attributes = n;
        e.preventDefault();
    },
    save(e) {
      this.showSpinner = true;
      const token = sessionStorage.getItem("token");
      const headers = {
        "Content-Type": "application/json",
        Authorization: "Bearer " + token,
      };
      var url = this.$BASE_URL + "/api/add_sensor/";
      axios
        .post(url, { 
            tag: this.tag, 
            description: this.description,  
            is_public_read: this.public_read,
            secret: this.secret,
            unit: this.unit,
            attributes: this.attributes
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

<style scoped>
.modal-mask {
  position: fixed;
  z-index: 9998;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
  overflow-y: auto;
  background-color: rgba(0, 0, 0, 0.5);
  transition: opacity 0.3s ease;
}

.modal-window {
  position: relative;
  display: flex;
  flex-direction: column;
  width: min(100%, 520px);
  max-height: calc(100vh - 32px);
  margin: 0;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: var(--paper);
  box-shadow: var(--shadow);
  z-index: 100;
}

.header {
  flex: 0 0 auto;
  height: auto;
  padding: 14px 20px;
  background: var(--marine);
  color: var(--paper);
  text-align: left;
  font-size: 15px;
  font-weight: 750;
}

.body {
  display: flex;
  flex: 1;
  min-height: 0;
  overflow: hidden;
  color: var(--ink);
  text-align: left;
}

.dialog-form {
  display: flex;
  flex: 1;
  flex-direction: column;
  width: 100% !important;
  height: auto !important;
  min-height: 0;
  margin: 0;
  padding: 0 !important;
  overflow: hidden;
  border: 0;
  border-radius: 0 !important;
  background: var(--paper) !important;
  box-shadow: none !important;
}

.dialog-fields { flex: 1; min-height: 0; overflow-y: auto; padding: 18px 20px 4px; }
.dialog-fields .form-group { margin-bottom: 13px; }
.dialog-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; padding: 14px 20px 18px; border-top: 1px solid var(--line); background: var(--paper); }
.dialog-actions .btn { position: static !important; width: 100%; min-width: 0; margin: 0; white-space: normal; }

@media (max-width: 480px) {
  .modal-mask { align-items: flex-end; padding: 8px; }
  .modal-window { width: 100%; max-height: calc(100vh - 16px); }
  .dialog-fields { padding: 15px 15px 4px; }
  .dialog-actions { padding: 12px 15px 15px; }
}
</style>
