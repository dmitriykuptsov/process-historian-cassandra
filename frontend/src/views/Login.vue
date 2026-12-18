<template>
  <div class="login-main">
    <div class="login-div">
      <div class="login-text">
        <h3>
          <span class="login-brand">Process<span class="brand-accent">Historian</span></span> storage and analytics service
        </h3>
      </div>
      <OkModal
        v-bind:header="header"
        v-bind:message="message"
        v-if="showDsModal"
        v-on:confirm="closeOkModal"
      />
      <form class="login-form">
        <div class="form-group">
          <label>Username</label>
          <div class="input-group input-group-lg">
            <div class="input-group-addon">
              <span class="input-group-text">
                <BootstrapIcon icon="person" size="2x" />
              </span>
            </div>
            <input
              type="text"
              autocomplete="username"
              required
              class="form-control form-control-lg"
              v-model="username"
            />
          </div>
        </div>
        <div class="form-group">
          <label>Password</label>
          <div class="input-group input-group-lg">
            <div class="input-group-append">
              <span class="input-group-text">
                <BootstrapIcon icon="lock" size="2x" />
              </span>
            </div>
            <input
              type="password"
              autocomplete="current-password"
              required
              class="form-control form-control-lg"
              v-model="password"
            />
          </div>
        </div>
        <div class="form-group" style="margin-top: 10px">
          <button @click="login" class="btn btn-marine btn-lg btn-block">
            <BootstrapIcon icon="arrow-right-square" size="1x" />
            Login
          </button>
        </div>
        <div class="form-group" v-if="failed" style="margin-top: 10px">
          <div class="alert alert-danger" role="alert">
            Invalid username or password
          </div>
        </div>
      </form>
    </div>
  </div>
</template>

<script>
import axios from "axios";
import OkModal from "../components/OkModal.vue";
import BootstrapIcon from "@dvuckovic/vue3-bootstrap-icons";

export default {
  name: "Login",
  data() {
    return {
      username: "",
      password: "",
      failed: false,
      message: "",
      header: "",
    };
  },
  methods: {
    login(e) {
      const data = { username: this.username, password: this.password };
      const headers = {
        "Content-Type": "application/json",
      };
      axios
        .post(this.$BASE_URL + "/auth/signin/", data, { headers })
        .then((response) => {
          if (response.data.success) {
            sessionStorage.setItem("token", response.data.token);
            this.$parent.isAuthenticated = true;
            this.$router.push("/sensors/");
          }
          this.failed = !response.data.success;
        });
      e.preventDefault();
    },
    closeOkModal() {
      this.showDsModal = false;
    },
  },
  components: {
    OkModal,
    BootstrapIcon,
  },
};
</script>

<style scoped>
h3 { color: #18363d; text-align: center; }
.login-brand { color: var(--ink); }
.brand-accent { color: var(--red); }
.login-text p { margin: 7px 0 0; color: #718083; text-align: center; font-size: 13px; }
</style>
