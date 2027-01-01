const getBase = () => getApp().globalData.baseUrl;
const request = (url) => new Promise((resolve, reject) => {
  wx.request({url: getBase() + url, method: "GET", success: res => resolve(res.data), fail: reject});
});
module.exports = { getBase, request };