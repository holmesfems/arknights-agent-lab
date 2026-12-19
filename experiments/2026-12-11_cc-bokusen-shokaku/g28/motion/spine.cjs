const r = require('@pixi-spine/runtime-3.8');
const loader = {};
for (const type of ['Region','BoundingBox','Mesh','Path','Point','Clipping']) {
  loader['new'+type+'Attachment'] = (_,name)=>new r[type+'Attachment'](name);
}
const raw = new Uint8Array(require('fs').readFileSync(0));
const skel = new r.SkeletonBinary(loader).readSkeletonData(raw);
process.stdout.write(JSON.stringify(skel.animations.map(a=>({
  name:a.name, duration:a.duration,
  events:a.timelines.flatMap(t=>(t.events||[]).map(e=>[e.data.name,e.time]))
}))));
