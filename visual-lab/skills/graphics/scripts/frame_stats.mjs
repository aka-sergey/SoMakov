// Feed one timestamp per rendered frame in milliseconds, after warm-up.
export function frameStats(timestamps, targetFps=60) {
  if (!Number.isFinite(targetFps)||targetFps<=0||typeof timestamps?.length!=='number'||typeof timestamps==='string') throw Error('Invalid cadence input');
  const budgetMs=1000/targetFps;
  const ms = [];
  if (timestamps.length < 3) throw Error('Need at least three rendered frames');
  for (let i=1;i<timestamps.length;i++) {
    if (!Number.isFinite(timestamps[i-1])||!Number.isFinite(timestamps[i])) throw Error("Numeric timestamps required");
    const d = timestamps[i]-timestamps[i-1];
    if (!Number.isFinite(d)||d<=0) throw Error('Expected increasing times in milliseconds');
    ms.push(d);
  }
  ms.sort((a,b)=>a-b);
  const mid=Math.floor(ms.length/2);
  return {targetFps,budgetMs,overBudget:ms.filter(d=>d>budgetMs+.05).length,worstMs:ms.at(-1),intervals:ms.length,medianMs:ms.length%2?ms[mid]:(ms[mid-1]+ms[mid])/2,
    p95Ms:ms[Math.ceil(ms.length*.95)-1],meanFps:1000*ms.length/(timestamps.at(-1)-timestamps[0])};
}
