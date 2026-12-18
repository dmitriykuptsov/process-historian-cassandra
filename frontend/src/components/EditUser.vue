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
      <div class="header">Editing user information</div>
      <div class="body">
        <form class="dialog-form">
          <div class="dialog-fields">
          <div class="form-group">
            <label>Username</label>
            <input
              type="text"
              class="form-control form-control-lg"
              v-model="user.username"
              disabled
            />
          </div>
          <div class="form-group">
            <label>Email</label>
            <input
              type="text"
              class="form-control form-control-lg"
              v-model="user.email"
              disabled
            />
          </div>
          <div class="form-group">
            <label>New password</label>
            <input
              type="password"
              class="form-control form-control-lg"
              v-model="user.password"
            />
          </div>
          </div>
          <div class="dialog-actions">
            <button type="button" @click="save" class="btn btn-marine btn-lg">
              Update user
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
  name: "EditUser",
  props: [],
  data() {
    return {
      username: null,
      email: null,
      password: null,
      showError: false,
      errorHeader: "Error",
      errorMessage: "",
      showSpinner: true,
      user: {}
    };
  },
  methods: {
    hideErrorMessage() {
        this.showError = false;
    },
    getUser() {
      this.showSpinner = true;
      const token = sessionStorage.getItem("token");
      const headers = {
        "Content-Type": "application/json",
        Authorization: "Bearer " + token,
      };
      const url = this.$BASE_URL + "/api/get_user/";
      axios.post(url, {
        }, { headers }).then((response) => {
        if (!response.data.auth_fail) {
          this.user = response.data.result;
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
      var url = this.$BASE_URL + "/api/update_password/";
      axios
        .post(url, { 
            username: this.user.username, 
            password: this.user.password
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
    this.getUser()
  },
  components: {
    Spinner,
    OkModal
  }
};
</script>
