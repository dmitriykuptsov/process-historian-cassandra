const { VueLoaderPlugin } = require('vue-loader');  // 👈 HERE (top of file)

module.exports = {
  module: {
    rules: [
      {
        test: /\.vue$/,
        loader: 'vue-loader'
      }
    ]
  },
  plugins: [
    new VueLoaderPlugin()  // 👈 AND HERE
  ]
};
