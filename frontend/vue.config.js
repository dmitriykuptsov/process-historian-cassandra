module.exports = {
  transpileDependencies: ['vue-router', 'chart.js'],
  devServer: {
    proxy: {
      "/api": { target: "http://localhost:5006" },
      "/auth": { target: "http://localhost:5006" },
      "/injection": { target: "http://localhost:5006" },
    },
  },
}
