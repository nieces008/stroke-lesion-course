const { request, getBase } = require("../../utils/api");
Page({
  data:{ base:"", stats:{}, split:{}, best:"", bestData:{}, models:{}, loading:true },
  onLoad(){ this.load(); },
  onShow(){ if(!this.data.loading) this.load(); },
  load(){
    this.setData({base:getBase()});
    request("/api/overview").then(d=>{
      if(!d.ok) return;
      const ms={};
      ["mlp","cnn","unet"].forEach(k=>{
        const x=d.models[k]; if(!x) return;
        ms[k]={paramsM:(x.params/1000000).toFixed(2)+" M", dice:x.test.dice.mean.toFixed(3), thr:x.threshold.toFixed(2), raw:x};
      });
      const s=Object.assign({}, d.stats, {meanVol:d.stats.lesion_volume_ml.mean.toFixed(1), medianVol:d.stats.lesion_volume_ml.median.toFixed(1)});
      this.setData({stats:s, split:d.split, best:d.best_model, bestData:ms[d.best_model]||{}, models:ms, loading:false});
    });
  },
  go(e){ wx.switchTab({url:e.currentTarget.dataset.url}); }
});