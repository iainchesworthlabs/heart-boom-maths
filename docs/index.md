---
# The landing page, https://iainchesworthlabs.com/heart-boom-maths/. Its words come from the copy deck,
# docs/site/landing.md, and tools/ci/check_site_pages.py fails when one of them is not on the page. Change the words
# there first. The links to the other pages are relative, so the page also works under a preview address.
#
# The App Store button is not a link, because the address is not known yet. When Apple publishes the app, make both
# "hbm-soon" elements links to it with the class "icl-button", remove "Not available yet", and change the words of the
# iPhone and iPad card that say "will".
#
# The deck's part "iCloud sync, if you want it" is not on the page. Add it as one more item of the "Information for
# parents" list when a released iPhone and iPad build shows the iCloud sync switch, and remove its name from
# DECK_OPTIONAL in tools/ci/check_site_pages.py.
#
# phone-boom.webp is a picture of the web version at the moment the bomb pops. The other pictures are the App Store
# ones (tools/store/make_screenshots.py).
template: marketing.html
title: Heart Boom Maths
title_tag: "Heart Boom Maths: a mental arithmetic game"
description: "Solve 10 sums before the heart bomb pops. This free mental arithmetic game is for children from 5 to 12 years old."
---
<section class="icl-hero icl-hero--app"><div class="icl-wrap"><div class="icl-hero__grid">
<div>
<p class="icl-eyebrow">Heart Boom Maths</p>
<h1><span>Solve 10 sums before the</span> <span class="hbm-punch">heart bomb pops!</span></h1>
<p class="icl-lead">You have 60 seconds. Each correct answer gives you more time. <strong>Be fast!</strong> If the time gets to zero, the heart bomb pops into a star burst.</p>
<div class="icl-actions">
<a class="icl-button hbm-big" href="app/">Play the free game</a>
<span class="hbm-soon">App Store version <small>Not available yet</small></span>
</div>
<p class="icl-hero__meta">The game is free, and it has no ads, no purchases and no accounts. It is for children from 5 to 12 years old.</p>
</div>
<div class="hbm-shots">
<figure class="hbm-tablet"><img src="assets/img/tablet-play.webp" width="900" height="1200" alt="An iPad shows level 5. The screen has the sum 12 + ? = 19 and 4 answers."></figure>
<figure class="icl-device"><img src="assets/img/phone-alert.webp" width="540" height="1173" alt="An iPhone shows 8 seconds on the timer. The heart bomb and the edge of the screen are red, and a large message shows the words BE FAST."></figure>
</div>
</div></div></section>

<section class="icl-section" id="play"><div class="icl-wrap hbm-center">
<h2>How to play a level</h2>
<p class="hbm-intro">A level is approximately 1 minute long. The title screen of the game gives you your task: "10 sums. 60 seconds. Beat the bomb!"</p>
<ol class="hbm-story">
<li><div class="icl-device"><img src="assets/img/phone-play.webp" width="540" height="1173" loading="lazy" alt="An iPhone shows level 5, with a sum, 4 answers, a hint button and the heart bomb with its timer."></div><h3>Read the sum</h3><p>What number do you add to 12 to get 19? Tap 1 of the 4 answers. If your answer is correct, you get points, 1 coin and more time.</p></li>
<li><div class="icl-device"><img src="assets/img/phone-streak.webp" width="540" height="1173" loading="lazy" alt="A correct answer has a check mark. A red badge shows X3, and the screen shows the new points and the added time."></div><h3>Get more points</h3><p>If you give 3 correct answers in a row, you get 2 times the points. If you give 6 correct answers in a row, you get 3 times the points!</p></li>
<li><div class="icl-device"><img src="assets/img/phone-alert.webp" width="540" height="1173" loading="lazy" alt="Level 7 has 8 seconds on the timer. The heart bomb and the edge of the screen are red."></div><h3>Be fast!</h3><p>When you have only 10 seconds, the screen shows "BE FAST!" and the heart bomb becomes red. A correct answer gives you more time.</p></li>
<li><div class="icl-device"><img src="assets/img/phone-boom.webp" width="540" height="1173" loading="lazy" alt="The timer is at zero. A star burst with the word BOOM replaces the heart bomb, with 2 small hearts near it."></div><h3>The heart bomb pops</h3><p>If the time gets to zero, the heart bomb pops into a star burst, and the game stops. You keep your coins. Tap PLAY AGAIN to start a new game.</p></li>
<li><div class="icl-device"><img src="assets/img/phone-level-clear.webp" width="540" height="1173" loading="lazy" alt="The screen after level 4 shows the word COMPLETE, the points, the new coins and a NEXT LEVEL button."></div><h3>Complete the level</h3><p>Solve 10 sums to complete the level. You get 10 points for each second that you did not use. Then the next level starts.</p></li>
</ol>
</div></section>

<section class="icl-section icl-section--tint" id="more"><div class="icl-wrap">
<h2>Play again and get a better score</h2>
<div class="hbm-chase">
<ul class="icl-points hbm-cards">
<li><h3>Top 10 scores</h3><p>The game keeps a top 10 list for each world. A maximum of 4 players can use 1 device. Who can get the best score?</p></li>
<li><h3>Win 1,000 coins</h3><p>Complete all 12 levels of the world Sums in Bomb mode. Your first win gives you 1,000 coins.</p></li>
<li><h3>Calm mode</h3><p>Play with no timer, no bomb and no points. You get 1 coin for each correct answer.</p></li>
<li><h3>Rush mode</h3><p>You have one timer of 60 seconds, and correct answers do not add time. How many sums can you solve?</p></li>
<li><h3>Endless mode</h3><p>After level 12 of each world, you can play endless mode. The levels become shorter and more difficult until the heart bomb pops.</p></li>
<li><h3>Hints</h3><p>A hint removes 2 wrong answers. It uses 2 coins. You get coins when you play, and you cannot buy them.</p></li>
</ul>
<div class="icl-device"><img src="assets/img/phone-top10.webp" width="540" height="1173" loading="lazy" alt="The top 10 list of the world Sums shows example names and scores. A new score is number 3 in the list."></div>
</div>
</div></section>

<section class="icl-section" id="levels"><div class="icl-wrap">
<h2>Play in four worlds</h2>
<p class="hbm-intro">Each world has 12 levels, and all the worlds are open from the start. When you complete a level, you can start a new game at that level.</p>
<div class="hbm-chase hbm-world-row">
<ul class="hbm-ladder hbm-worlds">
<li><h3>Sums</h3><p class="hbm-sum">8 + 5</p><p>Add and subtract.</p></li>
<li><h3>Number Bonds</h3><p class="hbm-sum">6 + ? = 10</p><p>Find the missing part of a total.</p></li>
<li><h3>Times Tables</h3><p class="hbm-sum">6 × 7</p><p>Multiply with the tables from 2 to 12.</p></li>
<li><h3>Sharing</h3><p class="hbm-sum">12 ÷ 3</p><p>Divide by the numbers from 2 to 12.</p></li>
</ul>
<div class="icl-device"><img src="assets/img/phone-new-game.webp" width="540" height="1173" loading="lazy" alt="The NEW GAME page has buttons for 4 worlds, 3 modes and 12 levels, and a START button."></div>
</div>
<h2>The sums become more difficult</h2>
<p class="hbm-intro">These are some of the levels in the world Sums. Some levels have a missing number, or sums with 3 or 4 numbers.</p>
<ol class="hbm-ladder">
<li><h3>Level 1</h3><p class="hbm-sum">2 + 3</p><p>Add numbers up to 5.</p></li>
<li><h3>Level 3</h3><p class="hbm-sum">9 − 4</p><p>Add and subtract numbers up to 10.</p></li>
<li><h3>Level 5</h3><p class="hbm-sum">12 + ? = 19</p><p>Find the missing number.</p></li>
<li><h3>Level 8</h3><p class="hbm-sum">24 + 17 − 9</p><p>Solve a sum with 3 numbers.</p></li>
<li><h3>Level 10</h3><p class="hbm-sum">24 + 31 + 8 − 15</p><p>Solve a sum with 4 numbers.</p></li>
<li><h3>Level 12</h3><p class="hbm-sum">640 − 275</p><p>Add and subtract numbers up to 1,000.</p></li>
</ol>
</div></section>

<section class="icl-section icl-section--tint" id="parents"><div class="icl-wrap">
<h2>Information for parents</h2>
<p class="hbm-intro">Your child can practise mental arithmetic with no ads, no shop and no chat.</p>
<div class="hbm-chase">
<ul class="icl-points hbm-cards">
<li><h3>Practice in mental arithmetic</h3><p>The wrong answers are usually near the correct answer. For example, a wrong answer can be 1 less or 10 more than the correct answer. Your child must solve each sum to be sure.</p></li>
<li><h3>Help after a wrong answer</h3><p>If your child taps a wrong answer, the screen shows "THE ANSWER IS" with the correct answer. Then the game shows the next sum. After the level, LOOK AGAIN shows the last 3 missed sums, each with a picture.</p></li>
<li><h3>Easy to stop</h3><p>A level is approximately 1 minute long. If your child leaves the game, the game pauses and saves the level. It sends no notifications and gives no daily rewards.</p></li>
<li><h3>No ads and no purchases</h3><p>The game has no ads, no purchases, no accounts and no chat. An adult must pass a parental gate before a link opens.</p></li>
<li><h3>No personal information</h3><p>The game collects no personal information. The functions that send data from your device are off until an adult turns them on.</p></li>
<li><h3>Play with the sound off</h3><p>Each sound also has a picture on the screen. Colour is never the only signal.</p></li>
</ul>
<div class="icl-device"><img src="assets/img/phone-look-again.webp" width="540" height="1173" loading="lazy" alt="The LOOK AGAIN page shows 2 missed sums, 2 × 1 = 2 and 2 × 4 = 8. Each sum has a picture with rows of dots."></div>
</div>
</div></section>

<section class="icl-section" id="platforms"><div class="icl-wrap">
<h2>Where you can play</h2>
<ul class="hbm-platforms">
<li>
<p class="hbm-state">Available now</p>
<h3>Web browser</h3>
<p>You can play in a recent version of Chrome, Edge, Firefox or Safari. The game is free, and you do not install it. The web version has no sound. It saves your game in your browser.</p>
<a class="icl-button" href="app/">Play the free game</a>
</li>
<li>
<p class="hbm-state">Available now</p>
<h3>Windows, Mac and Linux</h3>
<p>You can download the game from GitHub. It is free, with sound effects and music. You can play without an internet connection.</p>
<p>You must have Windows 11, macOS 26 on a Mac with an Apple processor, or Ubuntu 24.04. You can also use a later version. Windows and macOS show a warning first, because the files have no developer signature. The <a href="support/#install-the-game-on-a-computer">support page</a> tells you what to do.</p>
<a class="icl-button" href="https://github.com/iainchesworthlabs/heart-boom-maths/releases/latest">Download the game</a>
</li>
<li>
<p class="hbm-state">Not available yet</p>
<h3>iPhone and iPad</h3>
<p>The app will be free, with sound effects and music. You must have iOS 18 or iPadOS 18, or a later version. You can play without an internet connection.</p>
<span class="hbm-soon">App Store version <small>Not available yet</small></span>
</li>
</ul>
</div></section>

<section class="icl-section icl-section--tint" id="questions"><div class="icl-wrap">
<h2 class="hbm-center">Questions from parents</h2>
<div class="icl-faq">
<details open><summary>Is the game free?</summary><p>Yes, the game is free. It has no ads and no purchases. It is also open source software.</p></details>
<details><summary>My child is 5. Is the game too difficult?</summary><p>Level 1 has only addition, with numbers up to 5. Each correct answer gives your child more time. If the timer is too much for your child, select Calm mode, which has no timer. We recommend that you play the first game together.</p></details>
<details><summary>What does my child see when the time gets to zero?</summary><p>The cartoon heart bomb pops into a star burst. The screen shows 2 small hearts and the word "BOOM!" in large letters. No person or animal gets an injury.</p></details>
<details><summary>Does the game have times tables?</summary><p>Yes, the world Times Tables has the tables from 2 to 12. The world Sharing has division with the same numbers.</p></details>
<details><summary>Does the game have sound?</summary><p>The Windows, Mac and Linux version has sound effects and music, and you can turn them off. The iPhone and iPad app will have them too. The web version has no sound.</p></details>
<details><summary>Does the web version save my game?</summary><p>Yes, your browser saves the game on your device. A private window deletes the saved game when you close the window.</p></details>
<p class="hbm-faq-links"><a href="support/">Get help</a> &middot; <a href="privacy/">Read the privacy policy</a></p>
</div>
</div></section>

<section class="icl-section icl-hero--app hbm-last" id="last"><div class="icl-wrap hbm-center">
<img class="hbm-last__icon" src="assets/img/icon.png" width="96" height="96" loading="lazy" alt="The icon of Heart Boom Maths shows a pink heart bomb with a face and a fuse on a yellow square.">
<h2>Which world do you want to play first?</h2>
<p>Select a world and start now!</p>
<div class="icl-actions"><a class="icl-button hbm-big" href="app/">Play the free game</a></div>
</div></section>
