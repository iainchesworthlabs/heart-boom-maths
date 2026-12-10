---
# The landing page, https://iainchesworthlabs.com/heart-boom-maths/. Its words come from the copy deck,
# docs/site/landing.md, and tools/ci/check_site_pages.py fails when one of them is not on the page. Change the words
# there first. The links to the other pages are relative, so the page also works under a preview address.
#
# The App Store button is not a link, because the address is not known yet. When Apple publishes the app, make both
# "hbm-soon" elements links to it with the class "icl-button", and remove "Coming soon".
#
# The deck's feature "iCloud sync, if you want it" is not on the page. Add it as one more item of the feature list when a
# released iPhone and iPad build shows the iCloud sync switch, and remove its name from DECK_OPTIONAL in
# tools/ci/check_site_pages.py.
template: marketing.html
title: Heart Boom Maths
title_tag: "Heart Boom Maths: a mental arithmetic game"
description: "Answer the sum before the heart bomb pops. A free mental arithmetic game for children from 5 to 12 years old."
---
<section class="icl-hero icl-hero--app"><div class="icl-wrap"><div class="icl-hero__grid">
<div>
<img class="icl-hero__icon" src="assets/img/icon.png" width="80" height="80" alt="The icon of Heart Boom Maths: a smiling pink heart bomb with a lit fuse on a yellow square.">
<h1>Heart Boom Maths</h1>
<p class="hbm-tagline">Answer the sum before the heart bomb pops.</p>
<p class="icl-lead">Heart Boom Maths is a free mental arithmetic game for children from 5 to 12 years old. Add and subtract against a timer. If the time gets to zero, the heart bomb pops into a burst of stars.</p>
<div class="icl-actions">
<a class="icl-button" href="app/">Play in your browser</a>
<span class="hbm-soon">Get it on the App Store <small>Coming soon</small></span>
</div>
<p class="icl-hero__meta"><a href="support/">Get help</a> &middot; <a href="privacy/">Read the privacy policy</a></p>
</div>
<div class="hbm-shots">
<figure class="hbm-tablet"><img src="assets/img/tablet-play.webp" width="900" height="1200" alt="Level 5 on an iPad. The sum is 12 plus a missing number equals 19, with four answers below it."></figure>
<figure class="icl-device"><img src="assets/img/phone-title.webp" width="540" height="1173" alt="The title screen on an iPhone, with a heart bomb that smiles and a large PLAY button."></figure>
</div>
</div></div></section>

<section class="icl-section" id="features"><div class="icl-wrap">
<h2>Features</h2>
<ul class="icl-points">
<li><h3>Ten sums in each level</h3><p>Each sum has 4 answers. Tap the correct one. A correct answer adds time. A wrong answer removes 3 seconds, and the game shows you the correct answer.</p></li>
<li><h3>Twelve levels, then endless mode</h3><p>The first level adds numbers up to 5. The last level uses numbers up to 1,000. Some levels have a missing number, or 3 or 4 numbers in one sum. After level 12, endless mode gets harder until the time ends.</p></li>
<li><h3>Points, coins and hints</h3><p>Correct answers one after the other give you more points. They also give you coins. A hint costs 2 coins and removes 2 wrong answers.</p></li>
<li><h3>A player for each person</h3><p>As many as 4 players can use one device. Each player has their own coins and best score. All players use the same top 10 list.</p></li>
<li><h3>Play with the sound off</h3><p>Each sound also has a picture on the screen. Colour is never the only signal.</p></li>
<li><h3>No ads and no purchases</h3><p>The game has no ads, no purchases, no accounts, no chat and no notifications. It sends no data to us. A parental gate protects each link out of the game.</p></li>
</ul>
</div></section>

<section class="icl-section icl-section--tint" id="screenshots"><div class="icl-wrap">
<h2>Screenshots</h2>
<ul class="hbm-gallery">
<li><figure><div class="icl-device"><img src="assets/img/phone-play.webp" width="540" height="1173" loading="lazy" alt="Level 5, with the sum 12 plus a missing number equals 19, four answers, a hint button and the heart bomb timer."></div><figcaption>Answer before the heart bomb pops.</figcaption></figure></li>
<li><figure><div class="icl-device"><img src="assets/img/phone-streak.webp" width="540" height="1173" loading="lazy" alt="A correct answer with a check mark. A red badge shows X3, and the screen shows the new points and the added time."></div><figcaption>Correct answers in a row give more points.</figcaption></figure></li>
<li><figure><div class="icl-device"><img src="assets/img/phone-alert.webp" width="540" height="1173" loading="lazy" alt="Level 7 with 8 seconds left. The heart bomb and the edge of the screen are red, and a large message says to hurry."></div><figcaption>In the last 10 seconds, the timer turns red.</figcaption></figure></li>
<li><figure><div class="icl-device"><img src="assets/img/phone-level-clear.webp" width="540" height="1173" loading="lazy" alt="The screen after level 4, with a list of the points, the new coins and a NEXT LEVEL button."></div><figcaption>The time that is left becomes points.</figcaption></figure></li>
<li><figure><div class="icl-device"><img src="assets/img/phone-top10.webp" width="540" height="1173" loading="lazy" alt="The top 10 list with made-up names and scores. A new score is in third place."></div><figcaption>Put your name in the top 10.</figcaption></figure></li>
<li><figure><div class="icl-device"><img src="assets/img/phone-title.webp" width="540" height="1173" loading="lazy" alt="The title screen, with the player card at the top, then the PLAY, TOP 10 and settings buttons."></div><figcaption>Up to 4 players can use one device.</figcaption></figure></li>
</ul>
</div></section>

<section class="icl-section" id="platforms"><div class="icl-wrap">
<h2>Where to play</h2>
<ul class="hbm-platforms">
<li>
<h3>Web browser</h3>
<p>The web version is free and you do not install it. Use a recent version of Chrome, Edge, Firefox or Safari. The web version has no sound. It has no iCloud sync and no Game Center. It saves your game in the browser, apart from the app.</p>
<a class="icl-button" href="app/">Play in your browser</a>
</li>
<li>
<h3>iPhone and iPad</h3>
<p>The app is free. It needs iOS 18 or iPadOS 18, or a later version. You can play without an internet connection.</p>
<span class="hbm-soon">Get it on the App Store <small>Coming soon</small></span>
</li>
</ul>
</div></section>
