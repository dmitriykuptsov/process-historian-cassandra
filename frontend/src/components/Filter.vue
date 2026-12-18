<template>
  <div class="filter">
    <input type="search" class="form-control" v-model="filter" placeholder="Search tags" @keyup.enter="applyFilter" />
    <button type="button" @click="applyFilter" class="btn btn-marine">Filter</button>
    <button type="button" @click="clearFilter" class="btn btn-clear">Clear</button>
  </div>
</template>

<script>
export default {
  name: "Filter",
  props: ["filterVal"],
  watch: {
    filterVal: {
      deep: true,
      handler(n) {
        this.filter = n;
      },
    },
  },
  data() {
    return {
      filter: "",
    };
  },
  methods: {
    applyFilter() {
      this.$emit("filter", this.filter);
    },
    clearFilter() {
      this.filter = "";
      this.$emit("filter", this.filter);
    },
  },
};
</script>

<style scoped>
.filter { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; width: min(100%, 560px); }
.filter .form-control { flex: 1 1 180px; min-width: 120px; }
</style>
