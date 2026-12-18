<template>
  <div class="modal-mask ok-modal-mask">
    <div class="modal-window ok-modal-window">
      <div class="header">{{ header }}</div>
      <div class="message">{{ message }}</div>
      <div class="ok-modal-actions">
        <button type="button" @click="confirm" class="btn btn-marine">OK</button>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: "OkModal",
  props: ["header", "message"],
  data() {
    return {};
  },
  methods: {
    confirm() {
      this.$emit("confirm", {});
    },
  },
  mounted() {},
};
</script>
