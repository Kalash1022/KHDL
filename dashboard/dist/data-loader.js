// Bound both the HTTP response and JSON body read, including stalled transfers.
export async function fetchJson(url,{timeoutMs=10000,signal,...options}={}){
 const controller=new AbortController();let timedOut=false;
 const cancel=()=>controller.abort();
 if(signal?.aborted)cancel();else signal?.addEventListener('abort',cancel,{once:true});
 const timer=setTimeout(()=>{timedOut=true;controller.abort();},timeoutMs);
 try{
  const response=await fetch(url,{...options,signal:controller.signal});
  if(!response.ok)throw new Error(`Không tải được dữ liệu (HTTP ${response.status}).`);
  return await response.json();
 }catch(error){
  if(signal?.aborted)throw error;
  if(timedOut)throw new Error('Máy chủ phản hồi quá lâu. Kiểm tra terminal đang chạy dashboard rồi bấm Thử lại.');
  if(error instanceof TypeError)throw new Error('Mất kết nối với máy chủ dashboard. Khởi động lại dashboard rồi bấm Thử lại.');
  if(error instanceof SyntaxError)throw new Error('Dữ liệu trả về không đúng định dạng JSON. Kiểm tra terminal dashboard rồi thử lại.');
  throw error;
 }finally{
  clearTimeout(timer);signal?.removeEventListener('abort',cancel);
 }
}
