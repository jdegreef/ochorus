import type { NewFaithCopy } from './types';

const copy: NewFaithCopy = {
	seoTitle: 'New to the Faith: Your First Weeks as a Christian',
	seoDescription:
		'Just become a Christian? Start here: one short reading a day, a clear first book, and plain answers to the questions every new believer asks. Free, no account needed.',
	eyebrow: 'New to the Faith',
	title: 'Welcome. You’ve just begun.',
	letter: [
		'If you have recently put your trust in Jesus, this page is for you.',
		'You don’t need to know much yet. Nobody does at the start. The Christian life is learned a day at a time, and the people on these shelves learned it the same way you will.',
		'So start small. Read one short reading tonight, pray in your own words, and come back tomorrow. We’ll take the next few weeks one step at a time.'
	],
	free: 'Everything here is free, on any phone. You don’t need an account.',

	signoff: {
		text: 'Of this I am convinced: the one who started a good work in you will keep working at it until it is finished on the day of Christ Jesus.',
		ref: 'Philippians 1:6',
		version: 'OWB'
	},
	chapters: {
		label: 'On this page',
		tonight: 'Tonight',
		week: 'This week',
		month: 'This month',
		life: 'For life'
	},
	tonight: {
		eyebrow: 'Tonight',
		minutes: 'About %m% minutes',
		day: 'Day 1: %t%',
		items: ['Read Day 1 of the plan', 'Pray, in your own words', 'Come back tomorrow for Day 2']
	},
	welcomeBack: {
		title: 'Welcome back. Day %n% is ready.',
		body: 'Pick up where you left off. One short reading is enough for today.',
		button: 'Continue with Day %n%',
		bar: 'Day %n% · Continue',
		doneTitle: 'You finished the plan. Well done.',
		doneButton: 'Choose what to read next'
	},
	truths: {
		heading: 'Three things that are true of you now',
		note: 'Whatever you feel tonight, God says this about you.',
		items: [
			['You are forgiven.', '1 John 1:9'],
			['You are God’s child.', 'John 1:12'],
			['You are at peace with God.', 'Romans 5:1']
		]
	},
	feelings: {
		heading: 'However you feel is normal',
		body: 'You might feel joy, or relief, or not much at all. All of these are normal. Your faith rests on what God has done, not on how you feel tonight.'
	},
	notYet: {
		heading: 'What not to worry about yet',
		items: [
			'Understanding every part of the Bible',
			'Knowing the “right” way to pray',
			'Fixing your whole life this week',
			'Having an answer for everyone who asks'
		]
	},
	questionTabs: {
		label: 'Questions',
		order: 'In order',
		struggling: 'When it’s hard',
		quick: 'Quick answers'
	},
	wordsAll: 'See all ten words',
	closeSteps: {
		tonight: ['Tonight', 'Read Day 1, and pray in your own words.'],
		tomorrow: ['Tomorrow', 'Come back for Day 2. One short reading is enough.'],
		sunday: ['Sunday', 'Go to church. Ask the person who sent you where they go.']
	},
	hardDay: {
		button: 'Having a hard day?',
		heading: 'What’s going on?',
		chips: {
			again: 'I’ve messed up again',
			doubt: 'I have doubts',
			nothing: 'I don’t feel anything',
			far: 'God feels far away'
		},
		readNext: 'Read next',
		close: 'Close'
	},
	newLife: {
		ask: 'When did you believe?',
		askNote:
			'If you know the day, add it, and we’ll count the days with you. It stays on this phone.',
		dateLabel: 'The day you believed',
		set: 'Save the day',
		change: 'Change the date',
		clear: 'Remove the date',
		day: 'Day %n% of your new life',
		dayShort: 'Day %n%',
		since: 'You believed on %d%.',
		trackLabel: 'Milestones',
		milestones: {
			week: 'One week with Jesus',
			month: 'One month with Jesus',
			hundred: 'A hundred days with Jesus',
			year: 'One year with Jesus'
		},
		milestoneBody: 'You have read, prayed and kept going. That is how every Christian grows.',
		save: 'Save the card',
		send: 'Send to %name%',
		sendMessage: 'Today is Day %n% of my new life with Jesus. Thank you for sending me that page.',
		later: 'Not now'
	},
	sender: {
		heading: 'Add your name and a note',
		body: 'They’ll see your words at the top of the page when they open your link.',
		name: 'Your name',
		note: 'A short note (optional)',
		linkLabel: 'Your link',
		copy: 'Copy my link',
		copied: 'Link copied',
		banner: '%name% sent you this page'
	},
	baptism:
		'Ask your church about being baptised. It is how Christians have always said, in front of others, that they belong to Jesus.',
	teens: 'Are you a teenager? There’s a plan written for you.',
	startPlan: 'Start Day 1 tonight',
	planMeta: 'New to the Faith: one short reading a day for %n% days.',
	firstBookEyebrow: 'Your first book',
	firstBookWhy: 'Written for people taking their first steps. Plain chapters, full of good news.',
	readChapterOne: 'Read Chapter 1',
	chapterMinutes: 'About %m% minutes a chapter',

	share: 'Send this page to someone',
	shareHeading: 'Know someone who has just believed?',
	shareBody: 'Send them this page. It costs nothing, and they can start tonight.',
	shareMessage:
		'New to the faith? This page has a first book, one short reading a day for your first weeks, and plain answers to the big questions. It’s free on any phone, with no sign-up:',
	shareSubject: 'New to the faith? Start here',
	invite: {
		copy: 'Copy the message',
		copied: 'Copied',
		selected: 'Selected: press Ctrl+C, or long-press and Copy.',
		announced: 'Message copied',
		email: 'Email'
	},
	qr: {
		show: 'QR code',
		hide: 'Hide QR code',
		download: 'Download QR code',
		alt: (what) => `QR code: ${what}`
	},
	flyer: {
		print: 'Print a welcome card',
		eyebrow: 'Welcome to the family',
		title: 'Your first weeks with Jesus',
		line: 'A first book, one short reading a day, and plain answers to the big questions.',
		scan: 'Scan with your phone’s camera, or open',
		free: 'Free to read on any phone or computer. No ads, and no sign-up needed.'
	},

	gift: {
		heading: 'Send a first book, with a note from you',
		body: 'Pick one of the books on this page and add a few words of your own. They open it with your note. It’s free, and they won’t need an account.',
		button: 'Send a book with a note',
		choose: 'Which book?'
	},

	steps: {
		heading: 'Your first seven days',
		note: 'Small things for your first week. Tick them off as you go. There’s no rush.',
		count: '%n% of %m% done',
		allDone: 'All done. Keep going with one short reading a day.',
		mark: 'Mark as done',
		unmark: 'Mark as not done',
		next: 'Next',
		print: 'Print a bookmark',
		items: {
			plan: ['Read Day 1 of the plan', 'One short reading to begin'],
			book: ['Open Chapter 1 of your first book', 'This ticks itself when you start reading'],
			pray: ['Pray, in your own words', 'Thank God, and tell Him what is on your heart'],
			bible: ['Read John 1 in the Bible', 'Who Jesus is, from the start of John’s Gospel'],
			word: ['Learn one of the ten words', 'Mark one you know on the flashcards below'],
			tell: [
				'Tell one person you believe',
				'A friend, someone in your family, or the person who sent you this page'
			],
			church: ['Go to church this Sunday', 'Look for one that teaches the Bible']
		}
	},
	pathHeading: 'What just happened to me?',
	pathNote: 'Seven short answers, in order. Take one a day, or all seven this week.',
	pathStep: 'Step %n%',
	askingHeading: 'Questions you might be asking',
	askingNote: 'Every new Christian asks these. You are not the first.',
	asking: {
		doubt: 'I still have doubts',
		again: 'I’ve messed up again',
		now: 'What do I do now?'
	},
	ladderHeading: 'What should I read first?',
	ladderNote: 'Three books, in this order. Each one builds on the last.',
	rungs: ['First', 'Next', 'Then'],
	simpler: 'In simpler words',
	bibleHeading: 'Where do I start in the Bible?',
	bibleBody:
		'The Bible is a library of 66 books. You don’t start at page one. Begin with a Gospel, the story of Jesus, and let the rest open up from there.',
	bibleStart: 'Where to start in the Bible',
	bibleStory: 'The whole story in one sitting',
	noBible:
		'You don’t need to own a Bible. Every verse mentioned in a reading here opens with one tap.',
	wordsHeading: 'What do these Christian words mean?',
	wordsNote:
		'Christians use some words you may not have heard before. Here are the ten that matter most, each in one plain sentence.',
	wordsMore: 'All the words, explained',
	cards: {
		open: 'Practise them as flashcards',
		label: 'Flashcards',
		card: 'Card %n% of %m%',
		known: '%n% of %m% known',
		tap: 'Tap to see what it means',
		know: 'I know this one',
		knew: 'Known',
		back: 'Back',
		next: 'Next'
	},
	verses: {
		heading: 'Ten verses to hold on to',
		note: 'On a day you feel far from God, read these. They say what is true of you now, whatever you feel.',
		version: 'OWB',
		today: 'Today’s verse',
		keep: {
			heading: 'Keep them with you',
			note: 'Save any verse as your phone’s lock screen, and change it each week as you learn them. Or print all ten as cards for your wallet.',
			ground: 'Lock screen colour',
			grounds: { indigo: 'Night blue', amber: 'Amber', moss: 'Moss green', plum: 'Plum' },
			save: 'Save as lock screen',
			saving: 'Drawing it…',
			saved: 'Saved',
			print: 'Print as wallet cards'
		}
	},
	dailyHeading: 'What do I do each day?',
	dailyNote: 'Ten minutes, three small habits. They carry a new Christian a long way.',
	daily: {
		read: ['Read', 'One short reading. The plan sets it out for you, a day at a time.'],
		pray: ['Pray', 'Talk to God in your own words. If you don’t know what to say, pray a Psalm.'],
		tell: ['Tell', 'Tell one person what you read today, or what has changed in you.']
	},
	churchHeading: 'You were not meant to do this alone',
	churchBody:
		'Christians grow together. Find a church that teaches the Bible and talks about Jesus, and go this Sunday. If someone sent you this page, ask them where they go.',
	sermonsHeading: 'Six weeks on the basics',
	sermonsNote:
		'The new birth, forgiveness, assurance and growing in grace, one sermon a week. Each has questions to talk through with a friend.',
	livesHeading: 'Lives that began again',
	livesNote: 'How others came to faith, in their own words. Many of them struggled first.',
	friendsHeading: 'Friends who went before you',
	friendsNote: 'The writers you’ll meet here. Each one was new to the faith once.',
	plansHeading: 'When you finish',
	plansNote: 'More reading plans to keep going, one short reading a day.',

	questionsHeading: 'Questions new Christians ask',
	questions: [
		{
			q: 'I’ve just become a Christian. Where do I start?',
			a: 'Start with the New to the Faith reading plan: one short reading a day for your first weeks. Alongside it, read The Way to God by D. L. Moody, a short book written for people taking their first steps.'
		},
		{
			q: 'Do I need to buy a Bible?',
			a: 'Not to begin. Every Bible verse in the readings here opens with a tap, and the whole Bible can be read on Ochorus for free. Many people later like to have a printed Bible of their own.'
		},
		{
			q: 'What if I still have doubts?',
			a: 'Doubts are common, especially at the start. They don’t mean your faith isn’t real. Read “Can I be a Christian and have doubts?” and keep going with the daily readings.'
		},
		{
			q: 'What if I sin again?',
			a: 'You will, and so has every Christian before you. God’s forgiveness doesn’t run out. Confess it to Him, turn from it, and read “What is grace?” to see why you can be sure He forgives.'
		},
		{
			q: 'Do I have to go to church?',
			a: 'Christians are meant to grow together, so yes, find one. Look for a church that teaches the Bible and talks about Jesus. If someone sent you this page, ask them where they go.'
		},
		{
			q: 'Is all of this really free?',
			a: 'Yes. Every book, reading plan and article on Ochorus is free to read, with no account needed. A free account is optional: it keeps your place across your devices.'
		}
	],

	closeHeading: 'Start tonight',
	closeBody: 'One short reading is enough for today. We’ll be here tomorrow.',
	leaders: 'Helping someone take their first steps? See Ochorus for new believers'
};

export default copy;
