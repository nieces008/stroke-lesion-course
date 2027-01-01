const { request, getBase } = require("../../utils/api");
Page({
  data:{base:"", stats:{}, split:{}, loading:true},
  onLoad(){ this.setData({base:getBase()}); request("/api/overview").then(d=>{ if(d.ok){ const s=Object.assign({},d.stats,{meanVol:d.stats.lesion_volume_ml.mean.toFixed(1),medianVol:d.stats.lesion_volume_ml.median.toFixed(1),maxVol:d.stats.lesion_volume_ml.max.toFixed(0)}); this.setData({stats:s,split:d.split,loading:false}); } }); }
});