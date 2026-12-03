
After Thursday and on Gradescope (on the "FP Journal 4" assignment), you will:

Describe, for each piece of peer/mentor feedback that you wrote in your section notebook, how you addressed or plan to address it.
Write a list of questions you’d like to discuss with your mentor. These shouldn't be questions that you can answer for yourself or with an internet search. If you don't have any substantial questions, don't make up a question.
NOTE: You may not use AI to write, or even revise, what you submit on Gradescope. We want to see your thoughts in your words, and don't mind grammatical errors. You must have pushed your latest code and document changes to your GitHub repo when you submit your Gradescope work.

### Notes on peer critique ###

**Your peer reviewer's name:** Jordan Mittler

**My Notes During our Discussion:**
*   Jordan came up with a good hook for this app: Quizlet but for baseball 
*   He thought it was really cool, liked the UI and how it looked, felt pretty intuitive on how to use it

***Suggestions Jordan Made for me***
*   He suggested that I create a public link where people can create profiles and store their past data. For example if a user had stuggled with a previous hitter before the program would be able to reconize that and tell you how you've done against the past hitters.
    * I plan on working on this next. For other projects in the past I've used the site Supabase to help store user data. It's free for pretty small level MVP apps and it's got a pretty good interface. I'll talk about how my Problem Decomposition has changed after my feedback.
    * Once users can have profiles and logins, the app will be able to store past reports which will build on the users aersonal, I think it would be a cool feature to be able to add notes on a specific hitter if the user had pitched against them before.

*   Agreed with me that I should 100% do a visualization tab where the user can interactively "throw" their pitches to different opposing hitters.
    * After recieving this feedback from my mentor Aadity and my peer Jordan, I realized how important 
    * This is primary what I decided to work on since talking with Jordan on Thursday.
    * I created a Simulator feature for the app. Where the user can throw their pitches, as listed in their arsenal, against the team/hitter they're scouting. So far I've created a pretty redumentary javascript animations using Claude, But I plan on following Aadity's suggestion of finding a good javascript libraries for my animations. 
    * I found a good library Phaser.js, where online people frequently cite as being useful in creating game animations. I'm going to ask Claude to use Phaser.js in this Simulator feature. My next few commits will be dedicated to making an intuitive simulator and something that's easy to use.

### My Major Work done ###
* I had Claude build me a rudementary simulator game for the user to simulate pitching to different opposing lineups.
* First I wanted to make the animated ball flight look realistic. So I had Claude figure out the tragected ball flight from the different pitches' movement profiles on the "My Arsonal" page
* Then I had Claude make the animations more complex by adding tragectory lines to each pitch and dotted lines putting where the ball would go with no spin. 
* Upgraded the simulation by having Claude use Phaser.js, which is a library good for making animations in games. Claude was able to use Skills listed with the library along with functions in the library to create a cool backdrop, better ball flight, and a better animated hitter.
* Having Claude play around with multiple different animation styles for the hitter I finally found one that I liked. And the last thing I did with this feature was add the scouting report with the quick, short, and detailed options for it.
### What is Next? ###
* I plan on working on what Jordan suggested I work on next: make the app profile based
* I will link my app to Supabase and figure out how to make the URL public.
* I reached out to TrueMedia about an MiLB inguring about an student API for research on Friday and they haven't gotten back to me yet. I'm going to re-email them tomorrow and schedule send at 7:00am so hopefully someone at the company sees it and replies to me.  




#### Notes on mentor critique

**Your mentor's name:**
Aadity Sharma

**Notes From Mentor**
* Project is in a good spot: the ability to get reports with different selected detail is cool 
* Aadity liked the approach of getting MLB hitter data rather than trying to continue to find access to MiLB hitters
* She gave me a recomandation to use this javascript library that makes cool animations that AI is very good at creating
* I explained to her the problems with the RAG and the Free Gemni that I added. As its really slow and sometimes doesn't even work 
* She told me that I shouldn't focus on adding a AI model as if you can do anything without an AI model thats better. This reminded me immidently of the talk with Sid Pardeshi in Wednesdays class: where its better to use a program rather than an LLM because programs are deterministic whereas an AI LLM is not.
* Next steps she suggest was to contiune to follow my problem decomposition and then to send an email to TrueMedia asking for an API.

