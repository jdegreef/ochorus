import type { NewFaithCopy } from './types';

const copy: NewFaithCopy = {
	seoTitle: 'Nouveau dans la foi : vos premières semaines de chrétien',
	seoDescription:
		'Vous venez de devenir chrétien ? Commencez ici : une courte lecture par jour, un premier livre clair et des réponses simples aux questions de tout nouveau croyant. Gratuit, sans compte.',
	eyebrow: 'Nouveau dans la foi',
	title: 'Bienvenue. Vous venez de commencer.',
	letter: [
		'Si vous avez récemment mis votre confiance en Jésus, cette page est pour vous.',
		'Vous n’avez pas besoin d’en savoir beaucoup pour l’instant. Personne n’en sait beaucoup au début. La vie chrétienne s’apprend jour après jour, et les auteurs de ces rayons l’ont apprise comme vous allez l’apprendre.',
		'Alors commencez petit. Lisez une courte lecture ce soir, priez avec vos propres mots et revenez demain. Nous ferons les prochaines semaines un pas à la fois.'
	],
	free: 'Tout est gratuit ici, sur n’importe quel téléphone. Pas besoin de compte.',
	chapters: {
		label: 'Sur cette page',
		tonight: 'Ce soir',
		week: 'Cette semaine',
		month: 'Ce mois-ci',
		life: 'Pour la vie'
	},
	tonight: {
		eyebrow: 'Ce soir',
		minutes: 'Environ %m% minutes',
		day: 'Jour 1 : %t%',
		items: [
			'Lisez le jour 1 du plan',
			'Priez avec vos propres mots',
			'Revenez demain pour le jour 2'
		]
	},
	welcomeBack: {
		title: 'Bon retour. Le jour %n% vous attend.',
		body: 'Reprenez là où vous vous êtes arrêté. Une courte lecture suffit pour aujourd’hui.',
		button: 'Continuer avec le jour %n%',
		bar: 'Jour %n% · Continuer',
		doneTitle: 'Vous avez terminé le plan. Bravo.',
		doneButton: 'Choisir la suite'
	},
	truths: {
		heading: 'Trois choses vraies de vous dès maintenant',
		note: 'Quoi que vous ressentiez ce soir, voici ce que Dieu dit de vous.',
		items: [
			['Vous êtes pardonné.', '1 Jean 1.9'],
			['Vous êtes enfant de Dieu.', 'Jean 1.12'],
			['Vous êtes en paix avec Dieu.', 'Romains 5.1']
		]
	},
	feelings: {
		heading: 'Ce que vous ressentez est normal',
		body: 'Vous ressentez peut-être de la joie, du soulagement, ou pas grand-chose. Tout cela est normal. Votre foi repose sur ce que Dieu a fait, pas sur ce que vous ressentez ce soir.'
	},
	notYet: {
		heading: 'Ce qui peut attendre',
		items: [
			'Comprendre chaque partie de la Bible',
			'Savoir la « bonne » façon de prier',
			'Changer toute votre vie cette semaine',
			'Avoir réponse à toutes les questions'
		]
	},
	questionTabs: {
		label: 'Questions',
		order: 'Dans l’ordre',
		struggling: 'Quand c’est dur',
		quick: 'Réponses courtes'
	},
	wordsAll: 'Voir les dix mots',
	closeSteps: {
		tonight: ['Ce soir', 'Lisez le jour 1 et priez avec vos propres mots.'],
		tomorrow: ['Demain', 'Revenez pour le jour 2. Une courte lecture suffit.'],
		sunday: [
			'Dimanche',
			'Allez à l’église. Demandez à la personne qui vous a envoyé cette page où elle va.'
		]
	},
	hardDay: {
		button: 'Une journée difficile ?',
		heading: 'Que se passe-t-il ?',
		chips: {
			again: 'J’ai encore échoué',
			doubt: 'J’ai des doutes',
			nothing: 'Je ne ressens rien',
			far: 'Dieu me semble loin'
		},
		readNext: 'À lire',
		close: 'Fermer'
	},
	newLife: {
		ask: 'Quand avez-vous cru ?',
		askNote:
			'Si vous connaissez le jour, ajoutez-le : nous compterons les jours avec vous. Il reste sur ce téléphone.',
		dateLabel: 'Le jour où vous avez cru',
		set: 'Enregistrer le jour',
		change: 'Changer la date',
		clear: 'Retirer la date',
		day: 'Jour %n% de votre vie nouvelle',
		dayShort: 'Jour %n%',
		since: 'Vous avez cru le %d%.',
		trackLabel: 'Étapes',
		milestones: {
			week: 'Une semaine avec Jésus',
			month: 'Un mois avec Jésus',
			hundred: 'Cent jours avec Jésus',
			year: 'Un an avec Jésus'
		},
		milestoneBody: 'Vous avez lu, prié et persévéré. C’est ainsi que tout chrétien grandit.',
		save: 'Enregistrer la carte',
		send: 'Envoyer à %name%',
		sendMessage:
			'Aujourd’hui, c’est le jour %n% de ma vie nouvelle avec Jésus. Merci de m’avoir envoyé cette page.',
		later: 'Pas maintenant'
	},
	sender: {
		heading: 'Ajoutez votre nom et un mot',
		body: 'Vos mots s’afficheront en haut de la page quand la personne ouvrira votre lien.',
		name: 'Votre nom',
		note: 'Un petit mot (facultatif)',
		linkLabel: 'Votre lien',
		copy: 'Copier mon lien',
		copied: 'Lien copié',
		banner: '%name% vous a envoyé cette page'
	},
	baptism:
		'Parlez du baptême à votre Église. C’est ainsi que les chrétiens ont toujours dit, devant les autres, qu’ils appartiennent à Jésus.',
	teens: 'Vous êtes ado ? Un plan a été écrit pour vous.',
	startPlan: 'Commencer le jour 1 ce soir',
	planMeta: 'Nouveau dans la foi : une courte lecture par jour pendant %n% jours.',
	firstBookEyebrow: 'Votre premier livre',
	firstBookWhy:
		'Écrit pour ceux qui font leurs premiers pas. Des chapitres courts et simples, pleins de bonnes nouvelles.',
	readChapterOne: 'Lire le chapitre 1',
	chapterMinutes: 'Environ %m% minutes par chapitre',
	share: 'Envoyer cette page à quelqu’un',
	shareHeading: 'Vous connaissez quelqu’un qui vient de croire ?',
	shareBody: 'Envoyez-lui cette page. Elle ne coûte rien, et il peut commencer dès ce soir.',
	shareSubject: 'Nouveau dans la foi ? Commencez ici',
	shareMessage:
		'Nouveau dans la foi ? Cette page propose un premier livre, une courte lecture par jour pour vos premières semaines et des réponses simples aux grandes questions. Gratuit sur tout téléphone, sans inscription :',
	invite: {
		copy: 'Copier le message',
		copied: 'Copié',
		selected: 'Sélectionné : appuyez sur Ctrl+C, ou faites un appui long puis Copier.',
		announced: 'Message copié',
		email: 'E-mail'
	},
	qr: {
		show: 'Code QR',
		hide: 'Masquer le code QR',
		download: 'Télécharger le code QR',
		alt: (what) => `Code QR : ${what}`
	},
	flyer: {
		print: 'Imprimer une carte de bienvenue',
		eyebrow: 'Bienvenue dans la famille',
		title: 'Vos premières semaines avec Jésus',
		line: 'Un premier livre, une courte lecture par jour et des réponses simples aux grandes questions.',
		scan: 'Scannez avec l’appareil photo de votre téléphone, ou ouvrez',
		free: 'Gratuit, sur tout téléphone ou ordinateur. Sans publicité et sans inscription.'
	},
	gift: {
		heading: 'Offrez un premier livre, avec un mot de vous',
		body: 'Choisissez l’un des livres de cette page et ajoutez quelques mots. La personne l’ouvrira avec votre mot. C’est gratuit, sans compte.',
		button: 'Offrir un livre avec un mot',
		choose: 'Quel livre ?'
	},

	steps: {
		heading: 'Vos sept premiers jours',
		note: 'De petites choses pour votre première semaine. Cochez-les au fur et à mesure. Rien ne presse.',
		count: '%n% sur %m% faites',
		allDone: 'Tout est fait. Continuez avec une courte lecture par jour.',
		mark: 'Marquer comme fait',
		unmark: 'Marquer comme non fait',
		next: 'Prochaine étape',
		print: 'Imprimer un marque-page',
		items: {
			plan: ['Lisez le jour 1 du plan', 'Une courte lecture pour commencer'],
			book: [
				'Ouvrez le chapitre 1 de votre premier livre',
				'Cela se coche tout seul quand vous commencez à lire'
			],
			pray: [
				'Priez avec vos propres mots',
				'Remerciez Dieu et dites-lui ce que vous avez sur le cœur'
			],
			bible: ['Lisez Jean 1 dans la Bible', 'Qui est Jésus, dès le début de l’Évangile de Jean'],
			word: ['Apprenez l’un des dix mots', 'Ils sont plus bas sur cette page'],
			tell: [
				'Dites à une personne que vous croyez',
				'Un ami, quelqu’un de votre famille, ou la personne qui vous a envoyé cette page'
			],
			church: ['Allez à l’église dimanche', 'Cherchez-en une qui enseigne la Bible']
		}
	},
	pathHeading: 'Sept premières questions, dans l’ordre',
	pathNote: 'Chacune se lit rapidement. Une par jour, ou les sept cette semaine.',
	pathStep: 'Étape %n%',
	askingHeading: 'Les questions que vous vous posez peut-être',
	askingNote: 'Tout nouveau chrétien se les pose. Vous n’êtes pas le premier.',
	asking: {
		doubt: 'J’ai encore des doutes',
		again: 'J’ai encore échoué',
		now: 'Que dois-je faire maintenant ?'
	},
	ladderHeading: 'Des livres pour commencer',
	ladderNote: 'Lisez-les dans cet ordre. Chacun s’appuie sur le précédent.',
	rungs: ['D’abord', 'Ensuite', 'Puis'],
	simpler: 'En mots plus simples',
	bibleHeading: 'Lire la Bible',
	bibleBody:
		'La Bible est une bibliothèque de 66 livres. On ne commence pas à la première page. Commencez par un Évangile, l’histoire de Jésus, et laissez le reste s’ouvrir à partir de là.',
	bibleStart: 'Par où commencer dans la Bible',
	bibleStory: 'Toute l’histoire d’une seule traite',
	noBible:
		'Pas besoin de posséder une Bible. Chaque verset cité dans une lecture s’ouvre d’un simple toucher.',
	wordsHeading: 'Dix mots à connaître',
	wordsNote:
		'Les chrétiens emploient des mots que vous n’avez peut-être jamais entendus. Voici les dix qui comptent le plus, chacun en une phrase simple.',
	wordsMore: 'Tous les mots, expliqués',
	dailyHeading: 'Dix minutes par jour',
	dailyNote: 'Trois petites habitudes qui mènent loin un nouveau chrétien.',
	daily: {
		read: ['Lire', 'Une courte lecture. Le plan vous la prépare, jour après jour.'],
		pray: [
			'Prier',
			'Parlez à Dieu avec vos propres mots. Si vous ne savez pas quoi dire, priez un psaume.'
		],
		tell: [
			'Partager',
			'Dites à une personne ce que vous avez lu aujourd’hui, ou ce qui a changé en vous.'
		]
	},
	churchHeading: 'Vous n’êtes pas fait pour avancer seul',
	churchBody:
		'Les chrétiens grandissent ensemble. Trouvez une Église qui enseigne la Bible et parle de Jésus, et allez-y dimanche. Si quelqu’un vous a envoyé cette page, demandez-lui où il va.',
	sermonsHeading: 'Six semaines sur l’essentiel',
	sermonsNote:
		'La nouvelle naissance, le pardon, l’assurance du salut et la croissance dans la grâce, un sermon par semaine. Chacun propose des questions à discuter avec un ami.',
	livesHeading: 'Des vies qui ont recommencé',
	livesNote:
		'Comment d’autres sont venus à la foi, avec leurs propres mots. Beaucoup ont d’abord lutté.',
	friendsHeading: 'Des amis qui vous ont précédé',
	friendsNote: 'Les auteurs que vous rencontrerez ici. Chacun a été, un jour, nouveau dans la foi.',
	plansHeading: 'Quand vous aurez fini',
	plansNote: 'D’autres plans de lecture pour continuer, une courte lecture par jour.',
	questionsHeading: 'Les questions des nouveaux chrétiens',
	questions: [
		{
			q: 'Je viens de devenir chrétien. Par où commencer ?',
			a: 'Commencez par le plan de lecture Nouveau dans la foi : une courte lecture par jour pendant vos premières semaines. En parallèle, lisez Le chemin vers Dieu de D. L. Moody, un petit livre écrit pour ceux qui font leurs premiers pas.'
		},
		{
			q: 'Dois-je acheter une Bible ?',
			a: 'Pas pour commencer. Chaque verset des lectures s’ouvre d’un toucher, et toute la Bible se lit gratuitement sur Ochorus. Beaucoup aiment ensuite avoir leur propre Bible imprimée.'
		},
		{
			q: 'Et si j’ai encore des doutes ?',
			a: 'Les doutes sont fréquents, surtout au début. Ils ne veulent pas dire que votre foi n’est pas réelle. Parlez-en franchement à Dieu et continuez les lectures de chaque jour.'
		},
		{
			q: 'Et si je pèche encore ?',
			a: 'Cela arrivera, comme à tous les chrétiens avant vous. Le pardon de Dieu ne s’épuise pas. Confessez-le-lui, détournez-vous-en et continuez, sûr qu’il pardonne.'
		},
		{
			q: 'Dois-je aller à l’église ?',
			a: 'Les chrétiens sont appelés à grandir ensemble, alors oui, trouvez-en une. Cherchez une Église qui enseigne la Bible et parle de Jésus. Si quelqu’un vous a envoyé cette page, demandez-lui où il va.'
		},
		{
			q: 'Tout cela est-il vraiment gratuit ?',
			a: 'Oui. Tous les livres, plans de lecture et articles d’Ochorus se lisent gratuitement, sans compte. Un compte gratuit est facultatif : il garde votre place sur tous vos appareils.'
		}
	],
	closeHeading: 'Commencez ce soir',
	closeBody: 'Une courte lecture suffit pour aujourd’hui. Nous serons là demain.',
	leaders:
		'Vous accompagnez quelqu’un dans ses premiers pas ? Voir Ochorus pour les nouveaux croyants'
};

export default copy;
