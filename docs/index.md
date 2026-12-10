---
# The landing page, https://iainchesworthlabs.com/heart-boom-maths/. Its words come from the copy deck,
# docs/site/landing.md, and tools/ci/check_site_pages.py fails when one of them is not on the page. Change the words
# there first. The links to the other pages are relative, so the page also works under a preview address.
#
# The App Store button is not a link, because the address is not known yet. When Apple publishes the app, make both
# "hbm-soon" elements links to it with the class "icl-button", and remove "Coming soon".
#
# The deck's part "iCloud sync, if you want it" is not on the page. Add it as one more item of the "For parents" list
# when a released iPhone and iPad build shows the iCloud sync switch, and remove its name from DECK_OPTIONAL in
# tools/ci/check_site_pages.py.
#
# phone-boom.webp is a picture of the web version at the moment the bomb pops. The other pictures are the App Store
# ones (tools/store/make_screenshots.py).
template: marketing.html
title: Heart Boom Maths
title_tag: "Heart Boom Maths: a mental arithmetic game"
description: "10 sums. 60 seconds. Beat the bomb! A free addition and subtraction game for children from 5 to 12, with no ads and no purchases."
---
<section class="icl-hero icl-hero--app"><div class="icl-wrap"><div class="icl-hero__grid">
<div>
<p class="icl-eyebrow">A free maths game for ages 5 to 12</p>
<h1><span>10 sums.</span> <span>60 seconds.</span> <span class="hbm-punch">Beat the bomb!</span></h1>
<p class="icl-lead">The fuse is lit. Solve the sum and tap the answer to win more time. Too slow? <strong>BOOM!</strong> The heart bomb pops into a star burst.</p>
<div class="icl-actions">
<a class="icl-button hbm-big" href="app/">Play now for free</a>
<span class="hbm-soon">Get it on the App Store <small>Coming soon</small></span>
</div>
<p class="icl-hero__meta">No ads &middot; No purchases &middot; No accounts</p>
</div>
<div class="hbm-shots">
<figure class="hbm-tablet"><img src="assets/img/tablet-play.webp" width="900" height="1200" alt="Level 5 on an iPad. The sum is 12 plus a missing number equals 19, with four answers below it."></figure>
<figure class="icl-device"><img src="assets/img/phone-alert.webp" width="540" height="1173" alt="An iPhone with 8 seconds left. The heart bomb and the edge of the screen are red, and a large message says to hurry."></figure>
</div>
</div></div></section>

<section class="icl-section" id="play"><div class="icl-wrap hbm-center">
<h2>Tick, tick, BOOM!</h2>
<p class="hbm-intro">A level is 10 sums and takes about a minute. This is what happens.</p>
<ol class="hbm-story">
<li><div class="icl-device"><img src="assets/img/phone-play.webp" width="540" height="1173" loading="lazy" alt="Level 5, with the sum 12 plus a missing number equals 19, four answers, a hint button and the heart bomb timer."></div><h3>Here comes a sum</h3><p>12 plus what makes 19? Tap 1 of the 4 answers. If you are correct, you get points, a coin and more time.</p></li>
<li><div class="icl-device"><img src="assets/img/phone-streak.webp" width="540" height="1173" loading="lazy" alt="A correct answer with a check mark. A red badge shows X3, and the screen shows the new points and the added time."></div><h3>You build a streak</h3><p>Get 3 correct answers in a row and your points double. Get 6 in a row and they triple!</p></li>
<li><div class="icl-device"><img src="assets/img/phone-alert.webp" width="540" height="1173" loading="lazy" alt="Level 7 with 8 seconds left. The heart bomb and the edge of the screen are red, and a large message says to hurry."></div><h3>The heart turns red</h3><p>Only 10 seconds left! The screen tells you to hurry. One quick, correct answer can save you.</p></li>
<li><div class="icl-device"><img src="assets/img/phone-boom.webp" width="540" height="1173" loading="lazy" alt="The time is at zero. A star burst with the word BOOM is where the heart bomb was, and 2 small hearts fly out of it."></div><h3>BOOM!</h3><p>If the time gets to zero, the heart pops into a big star burst. Your coins stay safe. Tap PLAY AGAIN!</p></li>
<li><div class="icl-device"><img src="assets/img/phone-level-clear.webp" width="540" height="1173" loading="lazy" alt="The screen after level 4 says CLEAR, with a perfect level bonus, the points, the new coins and a NEXT LEVEL button."></div><h3>Or you clear it!</h3><p>Answer all 10 sums before the BOOM. The seconds that are left turn into points. Then comes the next level.</p></li>
</ol>
</div></section>

<section class="icl-section icl-section--tint" id="more"><div class="icl-wrap">
<h2>How far can you get?</h2>
<div class="hbm-chase">
<ul class="icl-points hbm-cards">
<li><h3>Climb the top 10</h3><p>Put your name on the list. As many as 4 players can share one device, so see who gets to the top.</p></li>
<li><h3>Win 1,000 coins</h3><p>Clear all 12 levels and you win the game. Your prize is 1,000 coins.</p></li>
<li><h3>Then try endless mode</h3><p>After level 12, the levels get shorter and harder. They continue until the heart pops.</p></li>
<li><h3>Stuck? Use a hint</h3><p>Spend 2 coins and 2 wrong answers disappear. You get coins when you play. Nobody can buy them.</p></li>
</ul>
<div class="icl-device"><img src="assets/img/phone-top10.webp" width="540" height="1173" loading="lazy" alt="The top 10 list with made-up names and scores. A new score is in third place."></div>
</div>
</div></section>

<section class="icl-section" id="levels"><div class="icl-wrap">
<h2><span class="hbm-line">It starts easy.</span> <span class="hbm-line">It does not stay easy.</span></h2>
<p class="hbm-intro">Level 1 adds numbers up to 5. Level 12 uses numbers up to 1,000. On the way up, you get missing numbers and longer sums.</p>
<ol class="hbm-ladder">
<li><h3>Level 1</h3><p class="hbm-sum">2 + 3</p><p>Add numbers up to 5.</p></li>
<li><h3>Level 3</h3><p class="hbm-sum">9 − 4</p><p>Add and subtract up to 10.</p></li>
<li><h3>Level 5</h3><p class="hbm-sum">12 + ? = 19</p><p>Find the missing number.</p></li>
<li><h3>Level 8</h3><p class="hbm-sum">24 + 17 − 9</p><p>Solve 3 numbers in one sum.</p></li>
<li><h3>Level 10</h3><p class="hbm-sum">24 + 31 + 8 − 15</p><p>Solve 4 numbers in one sum.</p></li>
<li><h3>Level 12</h3><p class="hbm-sum">640 − 275</p><p>Add and subtract up to 1,000.</p></li>
</ol>
</div></section>

<section class="icl-section icl-section--tint" id="parents"><div class="icl-wrap">
<h2>Why you can say yes</h2>
<p class="hbm-intro">You want your child to practise maths. You do not want ads, a shop or a chat with strangers. Here is what you get.</p>
<ul class="icl-points hbm-cards">
<li><h3>Real practice in mental maths</h3><p>The wrong answers are easy mistakes, such as 10 too many or 2 digits in the wrong order. Your child must solve each sum to be sure.</p></li>
<li><h3>A mistake shows the answer</h3><p>The game says NOT QUITE and shows the correct answer at once. Then the next sum comes, with a new chance.</p></li>
<li><h3>Easy to stop</h3><p>A level takes about a minute. If your child leaves the game, it pauses and saves. It sends no notifications and gives no daily rewards.</p></li>
<li><h3>Nothing to buy</h3><p>The game has no ads, no purchases, no accounts and no chat. A parental gate protects each link out of the game.</p></li>
<li><h3>Private from the start</h3><p>The game collects no personal information. Features that send data from your device stay off until an adult turns them on.</p></li>
<li><h3>Good with the sound off</h3><p>Play in a quiet room and miss nothing. Each sound also has a picture on the screen, and colour is never the only signal.</p></li>
</ul>
</div></section>

<section class="icl-section" id="platforms"><div class="icl-wrap">
<h2>Play it today</h2>
<ul class="hbm-platforms">
<li>
<p class="hbm-state">Ready now</p>
<h3>Web browser</h3>
<p>Play free in a recent version of Chrome, Edge, Firefox or Safari, with nothing to install. The web version has no sound. It saves your game in the browser, apart from the app.</p>
<a class="icl-button" href="app/">Play now for free</a>
</li>
<li>
<p class="hbm-state">Coming soon</p>
<h3>iPhone and iPad</h3>
<p>A free app with sound effects and music. It needs iOS 18 or iPadOS 18, or a later version. You can play without an internet connection.</p>
<span class="hbm-soon">Get it on the App Store <small>Coming soon</small></span>
</li>
</ul>
</div></section>

<section class="icl-section icl-section--tint" id="questions"><div class="icl-wrap">
<h2 class="hbm-center">Questions from parents</h2>
<div class="icl-faq">
<details open><summary>What does it cost?</summary><p>Nothing. The game is free, with no ads and no purchases. It is also open source software.</p></details>
<details><summary>My child is 5. Is it too hard?</summary><p>Level 1 only adds numbers up to 5, and each correct answer adds time. The timer is always on, so sit together for the first game.</p></details>
<details><summary>Is the bomb scary?</summary><p>No. It is a pink cartoon heart. When it pops, you see a star burst, 2 little hearts and the word BOOM. Nobody gets hurt.</p></details>
<details><summary>Does it have times tables?</summary><p>No. The game has addition and subtraction only.</p></details>
<details><summary>Is there sound?</summary><p>The iPhone and iPad app has sound effects and music, and you can turn each one off. The web version has no sound.</p></details>
<details><summary>Does the web version save my game?</summary><p>Yes, in your browser, on that device. A private window does not keep it after you close the window.</p></details>
<p class="hbm-faq-links"><a href="support/">Get help</a> &middot; <a href="privacy/">Read the privacy policy</a></p>
</div>
</div></section>

<section class="icl-section icl-hero--app hbm-last" id="last"><div class="icl-wrap hbm-center">
<img class="hbm-last__icon" src="assets/img/icon.png" width="96" height="96" loading="lazy" alt="The icon of Heart Boom Maths: a smiling pink heart bomb with a lit fuse on a yellow square.">
<h2>The fuse is lit.</h2>
<p>Can you clear all 12 levels?</p>
<div class="icl-actions"><a class="icl-button hbm-big" href="app/">Play now for free</a></div>
</div></section>
