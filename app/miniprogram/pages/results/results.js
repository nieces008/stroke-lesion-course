const { request, getBase } = require("../../utils/api");
Page({
  data:{base:"", models:{}, best:"", gallery:[], loading:true},
  onLoad(){
    this.setData({base:getBase()});
    Promise.all([request("/api/overview"), request("/api/gallery")]).then(([o,g])=>{
      const ms={};
      if(o.ok){
        ["mlp","cnn","unet"].forEach(k=>{
          const x=o.models[k];
          ms[k]={dice:x.test.dice.mean.toFixed(3), iou:x.test.iou.mean.toFixed(3), prec:x.test.precision.mean.toFixed(3), rec:x.test.recall.mean.toFixed(3), thr:x.threshold.toFixed(2), params:(x.params/1000000).toFixed(2)};
        });
      }
      this.setData({models:ms, best:o.best_model, gallery:(g.ok?g.items:[]), loading:false});
    });
  }
});