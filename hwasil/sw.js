/*
  © 2026 SUNGSOO. All rights reserved. 무단 복제·배포·개작을 금합니다.
*/
// 고양이 화실 설치용 서비스워커: 새 화면을 먼저 받되, 인터넷이 3초 넘게 느리면 받아 둔 화면을 바로 보여 줌
const C='hwasil-v1';
const PRE=['./', 'app.css?v=1', 'lines.js?v=1', 'app.js?v=1', 'games.js?v=1', 'img/blob_hi.png', 'img/blob_mask.png', 'img/blob_shade.png', 'img/box.webp', 'img/brow1.webp', 'img/brow2.webp', 'img/brow3.webp', 'img/brow4.webp', 'img/camera.webp', 'img/cat.webp', 'img/dad.webp', 'img/done.jpg', 'img/draw.webp', 'img/face.webp', 'img/frame.webp', 'img/home.jpg', 'img/l_bread.webp', 'img/l_gimbap.webp', 'img/l_shelf.webp', 'img/l_tteok.webp', 'img/mouth1.webp', 'img/mouth2.webp', 'img/mouth3.webp', 'img/mouth4.webp', 'img/o_apple.webp', 'img/o_balloon.webp', 'img/o_bell.webp', 'img/o_boot.webp', 'img/o_brush.webp', 'img/o_bulb.webp', 'img/o_butterfly.webp', 'img/o_cactus.webp', 'img/o_cup.webp', 'img/o_cupcake.webp', 'img/o_feather.webp', 'img/o_fish.webp', 'img/o_house.webp', 'img/o_key.webp', 'img/o_leaf.webp', 'img/o_mug.webp', 'img/o_mushroom.webp', 'img/o_pear.webp', 'img/o_pencil.webp', 'img/o_rocket.webp', 'img/o_teapot.webp', 'img/o_tent.webp', 'img/o_umbrella.webp', 'img/o_yarn.webp', 'img/order.webp', 'img/photo.webp', 'img/plate.webp', 'img/show.webp', 'img/sketch.webp', 'img/tube_b.webp', 'img/tube_r.webp', 'img/tube_w.webp', 'img/tube_y.webp', 'img/wait.webp', 'img/wall.jpg', 'img/yay.webp', 'font/Pretendard-Regular.subset.woff2', 'font/Pretendard-SemiBold.subset.woff2', 'font/Pretendard-Bold.subset.woff2', 'font/Pretendard-ExtraBold.subset.woff2', 'icon-192.png', 'icon-512.png', 'manifest.webmanifest', 'snd/done_1.mp3', 'snd/done_2.mp3', 'snd/eye_big.mp3', 'snd/eye_half.mp3', 'snd/eye_left.mp3', 'snd/eye_mid.mp3', 'snd/eye_right.mp3', 'snd/eye_same.mp3', 'snd/eye_small.mp3', 'snd/face_angry.mp3', 'snd/face_brow.mp3', 'snd/face_free.mp3', 'snd/face_happy.mp3', 'snd/face_mouth.mp3', 'snd/face_pick.mp3', 'snd/face_sad.mp3', 'snd/face_surprise.mp3', 'snd/line_no_r.mp3', 'snd/line_no_t.mp3', 'snd/line_r.mp3', 'snd/line_t.mp3', 'snd/mix_1.mp3', 'snd/mix_empty.mp3', 'snd/mix_more_b.mp3', 'snd/mix_more_r.mp3', 'snd/mix_more_w.mp3', 'snd/mix_more_y.mp3', 'snd/mix_over.mp3', 'snd/mix_wrong.mp3', 'snd/paper_1.mp3', 'snd/road_1.mp3', 'snd/road_out.mp3', 'snd/road_start.mp3', 'snd/shadow_1.mp3', 'snd/shadow_2.mp3', 'snd/shadow_no.mp3', 'snd/t1.mp3', 'snd/t10.mp3', 'snd/t11.mp3', 'snd/t12.mp3', 'snd/t2.mp3', 'snd/t3.mp3', 'snd/t4.mp3', 'snd/t5.mp3', 'snd/t6.mp3', 'snd/t7.mp3', 'snd/t8.mp3', 'snd/t9.mp3'];
const FONT=/^https:\/\/fonts\.(googleapis|gstatic)\.com\//;
self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(caches.open(C).then(c=>Promise.all(PRE.map(u=>c.add(u).catch(()=>{})))));});
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;
  if(FONT.test(r.url)){ // 제목 글꼴(Jua): 받아 둔 것이 있으면 그것부터
    e.respondWith(caches.match(r).then(v=>v||fetch(r).then(res=>{const c=res.clone();caches.open(C).then(x=>x.put(r,c));return res})));return;}
  if(new URL(r.url).origin!==location.origin)return;
  const net=fetch(r).then(res=>{if(res.ok){const c=res.clone();caches.open(C).then(x=>x.put(r,c));}return res});
  e.respondWith(new Promise(ok=>{let done=false;const give=v=>{if(!done&&v){done=true;ok(v)}};
    net.then(give).catch(()=>caches.match(r).then(v=>give(v||Response.error())));
    // 그림·글꼴·소리는 받아 둔 것을 바로 쓰고 새 것은 뒤에서 받음
    setTimeout(()=>caches.match(r).then(give),/\.(png|jpg|webp|woff2|mp3)$/.test(new URL(r.url).pathname)?0:3000);}));
  e.waitUntil(net.catch(()=>{}));});
