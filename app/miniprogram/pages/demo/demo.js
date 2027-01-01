const { request, getBase } = require("../../utils/api");
Page({
  data:{base:"", cases:[], caseIndex:0, labels:[], model:"unet", image:"", metrics:null, volume:0, threshold:0, loading:false},
  onLoad(){
    this.setData({base:getBase()});
    request("/api/cases").then(d=>{
      if(!d.ok) return;
      const labels=d.cases.map(c=>c.label+" · "+c.volume.toFixed(1)+" mL");
      let idx=0; for(let i=0;i<d.cases.length;i++){ if(d.cases[i].case_id===d.default) idx=i; }
      this.setData({cases:d.cases, labels, caseIndex:idx}, ()=>this.run());
    });
  },
  pick(e){ this.setData({caseIndex:Number(e.detail.value)}, ()=>this.run()); },
  setModel(e){ this.setData({model:e.currentTarget.dataset.m}, ()=>this.run()); },
  run(){
    const c=this.data.cases[this.data.caseIndex]; if(!c) return;
    const m=this.data.model;
    this.setData({loading:true});
    request("/api/predict?case="+c.case_id+"&model="+m).then(d=>{
      if(!d.ok){ wx.showToast({title:"加载失败",icon:"none"}); this.setData({loading:false}); return; }
      this.setData({image:this.data.base+"/overlay/"+m+"/"+c.case_id+".png?t="+Date.now(), metrics:d.metrics, volume:d.volume, threshold:d.threshold, loading:false});
    }).catch(()=>this.setData({loading:false}));
  }
});