const { request, getBase } = require("../../utils/api");
Page({
  data:{models:{}, base:""},
  onLoad(){ this.setData({base:getBase()}); request("/api/overview").then(d=>{ if(d.ok) this.setData({models:d.models}); }); }
});