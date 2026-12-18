function solve(model,values={}){
 const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),mv=(A,x)=>A.map(a=>dot(a,x)),mul=(A,B)=>A.map(a=>B[0].map((_,j)=>dot(a,B.map(b=>b[j])))),add=(a,b)=>a.map((v,i)=>v+b[i]);
 function rot([x,y,z],a){let c=Math.cos(a),s=Math.sin(a),k=1-c;return [[c+x*x*k,x*y*k-z*s,x*z*k+y*s],[y*x*k+z*s,c+y*y*k,y*z*k-x*s],[z*x*k-y*s,z*y*k+x*s,c+z*z*k]]}
 const X=[1,0,0],Y=[0,1,0],Z=[0,0,1],ref=new Map([[model.root,{p:[0,0,0],R:[X,Y,Z]}]]);
 return model.joints.map(j=>{
   if(Object.hasOwn(values,j.name)&&!Number.isFinite(values[j.name]))throw new Error("Non-finite pose");
   const base=ref.get(j.parent),[x,y,z]=j.rpy,q=Math.max(j.lo,Math.min(j.hi,Object.hasOwn(values,j.name)?values[j.name]:0));
   let R=mul(base.R,mul(rot(Z,z),mul(rot(Y,y),rot(X,x)))),p=add(base.p,mv(base.R,j.xyz)),axis=mv(R,j.axis);
   if(j.type==='prismatic')p=add(p,axis.map(v=>v*q));else R=mul(R,rot(j.axis,q));
   ref.set(j.child,{p,R});return {name:j.name,child:j.child,from:base.p,p,axis,q,R}
 })
}
// Local visual transforms compose after each link frame, including the root.
solve.visuals=function(model,values={}){
 const sequence=solve(model,values),frames=new Map([[model.root,{p:[0,0,0],R:[[1,0,0],[0,1,0],[0,0,1]]}]]);
 for(const x of sequence)frames.set(x.child,x);
 const mul=(A,v)=>A.map(row=>row.reduce((s,n,i)=>s+n*v[i],0));
 return Object.entries(model.visuals||{}).flatMap(([link,items])=>items.map(v=>{
   const f=frames.get(link),[a,b,c]=v.rpy.map(Math.cos),[d,e,g]=v.rpy.map(Math.sin);
   const cols=[[c*b,g*b,-e],[c*e*d-g*a,g*e*d+c*a,b*d],[c*e*a+g*d,g*e*a-c*d,b*a]].map(col=>mul(f.R,col));
   return {...v,link,p:mul(f.R,v.xyz).map((n,i)=>n+f.p[i]),R:[0,1,2].map(i=>cols.map(col=>col[i]))};
 }));
};
if(typeof module!=='undefined')module.exports=solve;
