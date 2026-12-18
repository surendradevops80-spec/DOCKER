"use strict";

const CUSTOMER_ID = "demo-customer-001";
const state = { products: [], cart: [], category: "All", search: "", sort: "featured", hero: 0 };
const $ = (id) => document.getElementById(id);

const categories = [
  {name:"Electronics",filter:"Electronics",image:"https://images.unsplash.com/photo-1498049794561-7780e7231661?auto=format&fit=crop&w=500&q=80"},
  {name:"Laptops",filter:"Laptops",image:"https://images.unsplash.com/photo-1496181133206-80ce9b88a853?auto=format&fit=crop&w=500&q=80"},
  {name:"Mobiles",filter:"Mobiles",image:"https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?auto=format&fit=crop&w=500&q=80"},
  {name:"Audio",filter:"Audio",image:"https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=500&q=80"},
  {name:"Fashion",filter:"Fashion",image:"https://images.unsplash.com/photo-1523381210434-271e8be1f52b?auto=format&fit=crop&w=500&q=80"},
  {name:"Home & Living",filter:"Home",image:"https://images.unsplash.com/photo-1556911220-bff31c812dba?auto=format&fit=crop&w=500&q=80"}
];
const slides = [
  {kicker:"THE NOVA COLLECTION",title:"Find your next<br><em>favourite thing.</em>",description:"Discover smart technology, everyday style and essentials picked for you.",image:"https://images.unsplash.com/photo-1496181133206-80ce9b88a853?auto=format&fit=crop&w=1000&q=85",alt:"Laptop"},
  {kicker:"TECH THAT MOVES YOU",title:"Upgrade your<br><em>everyday.</em>",description:"Explore devices and accessories designed to keep you connected.",image:"https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?auto=format&fit=crop&w=1000&q=85",alt:"Smartphone"},
  {kicker:"STYLE YOUR WAY",title:"Make room for<br><em>something new.</em>",description:"Fresh finds and everyday essentials to make life feel more you.",image:"https://images.unsplash.com/photo-1523381210434-271e8be1f52b?auto=format&fit=crop&w=1000&q=85",alt:"Fashion"}
];

function escapeHTML(value) {
  return String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
function money(value) {
  return new Intl.NumberFormat("en-IN",{style:"currency",currency:"INR",maximumFractionDigits:2}).format(Number(value || 0));
}
async function api(path, options={}) {
  const response = await fetch(path,{...options,headers:{"Content-Type":"application/json",...(options.headers||{})}});
  const data = await response.json().catch(()=>({detail:"Unexpected server response"}));
  if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
  return data;
}
function notify(message) {
  const toast=$("toast"); toast.textContent=message; toast.classList.add("show");
  clearTimeout(notify.timer); notify.timer=setTimeout(()=>toast.classList.remove("show"),2600);
}
function renderCategories() {
  $("category-list").innerHTML=categories.map(c=>`
    <button class="category-card" type="button" data-category="${c.filter}">
      <div class="category-image"><img src="${c.image}" alt="${c.name}" loading="lazy"></div>
      <b>${c.name}</b><small>Explore collection →</small>
    </button>`).join("");
}
function productCategory(product) {
  if (product.category) return product.category;
  const text=`${product.sku} ${product.name} ${product.description}`.toLowerCase();
  if (/lap|notebook|computer/.test(text)) return "Laptops";
  if (/phone|mobile/.test(text)) return "Mobiles";
  if (/headphone|audio|speaker|earbud/.test(text)) return "Audio";
  if (/monitor|screen|keyboard|mouse|gaming|console/.test(text)) return "Electronics";
  if (/shirt|shoe|sneaker|fashion|backpack|watch/.test(text)) return "Fashion";
  return "Home";
}
function categoryGroup(category) {
  if (["Laptops","Mobiles","Audio","Electronics"].includes(category)) return "Electronics";
  if (category==="Fashion") return "Fashion";
  return "Home";
}
function renderProducts() {
  let list=state.products.filter(p=>{
    const category=productCategory(p), group=categoryGroup(category);
    const matchesCategory=state.category==="All" || category===state.category || group===state.category;
    const term=state.search.toLowerCase();
    const matchesSearch=!term || `${p.name} ${p.description} ${p.sku} ${category}`.toLowerCase().includes(term);
    return matchesCategory && matchesSearch;
  });
  if(state.sort==="price-low") list.sort((a,b)=>Number(a.price)-Number(b.price));
  if(state.sort==="price-high") list.sort((a,b)=>Number(b.price)-Number(a.price));
  if(state.sort==="name") list.sort((a,b)=>a.name.localeCompare(b.name));
  $("result-count").textContent=`${list.length} product${list.length===1?"":"s"}`;
  $("empty-products").hidden=list.length!==0;
  $("product-list").innerHTML=list.map(p=>{
    const category=productCategory(p), image=p.image_url || fallbackImage(category);
    return `<article class="product-card">
      <div class="product-image"><img src="${escapeHTML(image)}" alt="${escapeHTML(p.name)}" loading="lazy" onerror="this.onerror=null;this.src='${fallbackImage(category)}'"><span class="product-label">${escapeHTML(category)}</span></div>
      <div class="product-info"><span class="product-category">${escapeHTML(p.sku || "NOVACART PICK")}</span>
      <h3>${escapeHTML(p.name)}</h3><p class="product-description">${escapeHTML(p.description)}</p>
      <div class="product-bottom"><b class="product-price">${money(p.price)}</b><span class="stock-label">${p.stock>0?`${p.stock} available`:"Out of stock"}</span></div>
      <button class="add-button" type="button" data-add="${p.id}" ${p.stock<=0?"disabled":""}>${p.stock>0?"Add to cart +":"Out of stock"}</button></div></article>`;
  }).join("");
}
function fallbackImage(category) {
  const found=categories.find(c=>c.filter===category || (category==="Electronics"&&c.filter==="Electronics"));
  return found?found.image:categories[0].image;
}
async function loadProducts() {
  $("catalog-status").textContent="Loading live catalogue from NovaCart API…";
  try {
    const data=await api("/api/v1/products");
    state.products=data.products||[];
    $("catalog-status").textContent="Live catalogue · Connected to NovaCart product API";
    renderProducts();
  } catch(error) {
    $("catalog-status").textContent="Unable to load catalogue. Please refresh.";
    $("product-list").innerHTML=`<div class="loading-state">Catalogue unavailable: ${escapeHTML(error.message)}</div>`;
    throw error;
  }
}
function renderCart() {
  const count=state.cart.reduce((sum,item)=>sum+Number(item.quantity),0);
  const total=state.cart.reduce((sum,item)=>sum+Number(item.line_total),0);
  $("cart-count").textContent=count;
  $("cart-total").textContent=money(total);
  $("summary-subtotal").textContent=money(total);
  $("checkout-button").disabled=state.cart.length===0;
  if(!state.cart.length) {
    $("cart-items").innerHTML='<div class="cart-empty">Your cart is waiting for something great.</div>';
    return;
  }
  $("cart-items").innerHTML=state.cart.map(item=>`
    <div class="cart-item"><div><b>${escapeHTML(item.name)}</b><small>${money(item.unit_price)} × ${item.quantity}</small></div>
    <strong>${money(item.line_total)}</strong>
    <button class="remove-button" type="button" data-remove="${item.product_id}">Remove</button></div>`).join("");
}
async function loadCart() {
  try { const data=await api(`/api/v1/cart/${encodeURIComponent(CUSTOMER_ID)}`); state.cart=data.items||[]; renderCart(); }
  catch(error){ $("cart-message").textContent=`Cart unavailable: ${error.message}`; }
}
async function addToCart(id) {
  const product=state.products.find(p=>Number(p.id)===Number(id));
  if(!product) return;
  try {
    await api("/api/v1/cart/items",{method:"POST",body:JSON.stringify({customer_id:CUSTOMER_ID,product_id:Number(id),quantity:1})});
    await loadCart(); notify(`${product.name} added to your cart`);
  } catch(error){ notify(error.message); }
}
async function removeFromCart(id) {
  try {
    await api(`/api/v1/cart/${encodeURIComponent(CUSTOMER_ID)}/items/${Number(id)}`,{method:"DELETE"});
    await loadCart(); notify("Item removed from cart");
  } catch(error){ $("cart-message").textContent=error.message; }
}
async function placeOrder() {
  if(!state.cart.length) return;
  const button=$("checkout-button"); button.disabled=true; button.textContent="Placing order…";
  $("cart-message").textContent="";
  try {
    const key=window.crypto?.randomUUID ? crypto.randomUUID() : `nova-${Date.now()}-${Math.random().toString(16).slice(2)}`;
    const order=await api("/api/v1/orders",{method:"POST",headers:{"Idempotency-Key":key},body:JSON.stringify({customer_id:CUSTOMER_ID})});
    $("order-result").hidden=false;
    $("order-result").innerHTML=`<b>Order placed successfully!</b><br>Order #${escapeHTML(order.order_id)} · ${escapeHTML(order.status)}<br>Total: ${money(order.total_amount)}`;
    notify(`Order #${order.order_id} placed successfully`);
    await loadCart(); await loadProducts();
  } catch(error) {
    $("cart-message").textContent=`Checkout failed: ${error.message}`;
    notify(error.message);
  } finally {
    button.innerHTML='Place order <span>→</span>';
    button.disabled=state.cart.length===0;
  }
}
function setCategory(category) {
  state.category=category; state.search="";
  $("search-input").value="";
  document.querySelectorAll(".filter-chip").forEach(b=>b.classList.toggle("active",b.dataset.filter===category));
  $("product-heading").textContent=category==="All"?"Popular right now":`${category} collection`;
  renderProducts(); $("products").scrollIntoView({behavior:"smooth"});
}
function showSlide(index) {
  state.hero=(index+slides.length)%slides.length;
  const slide=slides[state.hero];
  $("hero-kicker").textContent=slide.kicker;
  $("hero-title").innerHTML=slide.title;
  $("hero-description").textContent=slide.description;
  $("hero-image").src=slide.image;
  $("hero-image").alt=slide.alt;
  $("hero-dots").innerHTML=slides.map((_,i)=>`<button class="hero-dot ${i===state.hero?"active":""}" data-slide="${i}" aria-label="Slide ${i+1}"></button>`).join("");
  $("hero-progress").style.width=`${((state.hero+1)/slides.length)*100}%`;
}
$("category-list").addEventListener("click",e=>{const button=e.target.closest("[data-category]");if(button)setCategory(button.dataset.category);});
$("product-list").addEventListener("click",e=>{const button=e.target.closest("[data-add]");if(button)addToCart(button.dataset.add);});
$("cart-items").addEventListener("click",e=>{const button=e.target.closest("[data-remove]");if(button)removeFromCart(button.dataset.remove);});
$("filter-row").addEventListener("click",e=>{const button=e.target.closest("[data-filter]");if(button)setCategory(button.dataset.filter);});
$("search-form").addEventListener("submit",e=>{e.preventDefault();state.search=$("search-input").value.trim();state.category="All";renderProducts();$("product-heading").textContent=state.search?`Results for “${state.search}”`:"Popular right now";});
$("search-input").addEventListener("input",e=>{state.search=e.target.value.trim();renderProducts();});
$("search-category").addEventListener("change",e=>{state.category=e.target.value==="All"?"All":e.target.value;renderProducts();});
$("sort-select").addEventListener("change",e=>{state.sort=e.target.value;renderProducts();});
$("clear-filters").addEventListener("click",()=>{state.search="";$("search-input").value="";setCategory("All");});
$("checkout-button").addEventListener("click",placeOrder);
$("cart-jump").addEventListener("click",()=>$("cart").scrollIntoView({behavior:"smooth"}));
$("hero-prev").addEventListener("click",()=>showSlide(state.hero-1));
$("hero-next").addEventListener("click",()=>showSlide(state.hero+1));
$("hero-dots").addEventListener("click",e=>{const b=e.target.closest("[data-slide]");if(b)showSlide(Number(b.dataset.slide));});
document.querySelectorAll("[data-nav-category]").forEach(a=>a.addEventListener("click",()=>setCategory(a.dataset.navCategory)));
$("account-button").addEventListener("click",()=>notify("Guest shopping session"));
renderCategories(); showSlide(0);
loadProducts().catch(()=>{}); loadCart();
setInterval(()=>showSlide(state.hero+1),7000);
