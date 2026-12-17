// A classic script can explain module-loading failures before app.js starts.
(()=>{
 const showError=()=>{
  const content=document.getElementById('page-content');
  if(!content)return;
  content.innerHTML='<div class="error-state" role="alert"><h1>Chưa tải được giao diện</h1><p>Không tải được mã giao diện từ máy chủ. Kiểm tra terminal dashboard còn chạy, sau đó tải lại trang. Nếu đang dùng trình duyệt trong VS Code, hãy mở địa chỉ này bằng Chrome hoặc Edge.</p><button class="button button-primary" type="button" id="bootstrap-retry">Thử lại</button></div>';
  document.getElementById('bootstrap-retry').addEventListener('click',()=>location.reload());
 };
 const timer=setTimeout(showError,10000);
 import('./app.js').then(()=>clearTimeout(timer)).catch(()=>{clearTimeout(timer);showError();});
})();
