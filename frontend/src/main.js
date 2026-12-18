import { createApp } from "vue";
import App from "./App.vue";
import "bootstrap/dist/css/bootstrap.min.css";
import "@/assets/css/main.css";
import router from "./router";

const app = createApp(App);
app.config.globalProperties["$BASE_URL"] = process.env.VUE_APP_API_URL || "";
app.use(router);
app.mount("#app");
