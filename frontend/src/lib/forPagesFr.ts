import { languageName, listOf } from './forChrome';
import type { ForPage, ForShelfSpec } from './forPages';
import { LIVE_LOCALES } from './live-locales.generated';

/**
 * The French "Ochorus pour …" pages: one per English page in `FOR_PAGES`, same
 * slugs, same order, same shape. They are written for the French library as it
 * is, not translated word for word — French holds fewer books and sermons, no
 * quotation pages, no printable guides and no downloads, so every shelf, plan,
 * writer and sermon series here is drawn from what French readers can open,
 * and no claim leans on what only the English library has.
 *
 * Imports only types from './forPages' (it imports this module's values).
 * Keep every claim true of the live French site. Nothing here mentions how a
 * translation was made — review state is admin-only (root CLAUDE.md).
 */

/** The live languages besides French and English, by their French names. */
const OTHER_LANGUAGES = (LIVE_LOCALES as readonly string[])
	.filter((l) => l !== 'fr' && l !== 'en')
	.map((l) => languageName(l, 'fr'));
/** "en français comme en anglais, et aussi en espagnol, en swahili et en portugais". */
const IN_LANGUAGES = `en français comme en anglais${
	OTHER_LANGUAGES.length ? `, et aussi ${listOf(OTHER_LANGUAGES.map((n) => `en ${n}`), 'et')}` : ''
}`;

const FREE_ANSWER =
	'Oui. Chaque livre et chaque sermon d’Ochorus se lit gratuitement, sans abonnement, sans paiement et sans publicité. Les classiques eux-mêmes appartiennent au domaine public, et Ochorus est un ministère, pas une entreprise.';

const ACCOUNT_ANSWER =
	'Non. Tout le monde peut lire sans s’inscrire. Un compte gratuit reste possible : il garde la progression, les notes et les livres enregistrés d’un lecteur à jour sur tous ses appareils.';

/** A sermon series two pages share, so a replaced pick changes both. */
const PRAYER_SPIRIT_SERIES: ForShelfSpec = {
	title: 'Six semaines sur la prière et l’Esprit',
	note: 'Spurgeon, Finney, Simpson et Catherine Booth sur la prière et la vie dans l’Esprit : un sermon par semaine, lu chez soi et discuté ensemble.',
	picks: [
		'the-golden-key-of-prayer',
		'order-and-argument-in-prayer',
		'prevailing-prayer',
		'the-ravens-cry',
		'filled-with-the-spirit',
		'the-holy-ghost',
		'god-glorified-in-mans-dependence',
		'walking-with-god'
	]
};

const CHRIST_GRACE_SERIES: ForShelfSpec = {
	title: 'Six semaines sur Christ et sa grâce',
	note: 'Le cœur de l’Évangile, de Luther à Moody : qui est Christ, et ce que fait sa grâce.',
	picks: [
		'the-appearing-of-the-grace-of-god',
		'behold-the-lamb-of-god',
		'the-dying-thief',
		'christ-the-believers-wisdom',
		'the-excellency-of-christ',
		'the-resurrection-of-jesus',
		'every-mans-need-of-a-refuge',
		'rest'
	]
};

export const FOR_PAGES_FR: ForPage[] = [
	{
		slug: 'churches',
		title: 'Une bibliothèque chrétienne gratuite pour toute votre Église',
		lead: 'Ochorus met les grands classiques de la foi dans la poche de chaque membre : Murray, Spurgeon, Bunyan, Augustin, Moody et bien d’autres, en livres et en sermons, gratuits sur n’importe quel téléphone ou ordinateur. Sans abonnement, sans licence, sans budget.',
		seoTitle: 'Livres chrétiens gratuits pour les Églises',
		seoDescription:
			'Classiques chrétiens, sermons et plans de lecture pour toute votre Église, gratuits sur téléphone ou ordinateur. Sans abonnement et sans inscription.',
		primary: { href: '#plans', label: 'Choisir un plan à lire ensemble' },
		secondary: { href: '/books', label: 'Explorer la bibliothèque' },
		pointsHeading: 'Pourquoi les Églises utilisent Ochorus',
		points: [
			{
				icon: 'book',
				title: 'Gratuit pour chaque membre',
				body: 'Chaque livre et chaque sermon se lit gratuitement, et personne n’a besoin de compte. Partagez un seul lien depuis la chaire ou dans la lettre d’information de l’Église : chacun peut commencer à lire le jour même.',
				link: { href: '/books', label: 'Parcourir les livres' }
			},
			{
				icon: 'calendar',
				title: 'Lire ensemble, un chapitre par jour',
				body: 'Les plans de lecture font parcourir un livre à toute une assemblée, une courte lecture par jour. Ils conviennent à une série de prédications, au Carême, à une saison de prière ou à un parcours pour nouveaux croyants.',
				link: { href: '/plans', label: 'Voir les plans de lecture' }
			},
			{
				icon: 'mic',
				title: 'Les sermons des grands prédicateurs',
				body: 'Des sermons de Spurgeon, Moody, Wesley, Whitefield, Edwards et d’autres, souvent accompagnés de questions d’étude. Une aide pour préparer une prédication, et assez courts pour une semaine d’étude.',
				link: { href: '/sermons', label: 'Lire les sermons' }
			},
			{
				icon: 'globe',
				title: 'Dans les langues de votre assemblée',
				body: `Les livres paraissent en éditions complètes ${IN_LANGUAGES}. D’autres langues suivront, pour que chacun puisse lire dans sa propre langue.`
			}
		],
		ideasHeading: 'Des idées pour votre Église',
		ideas: [
			{
				title: 'Un plan de lecture pour toute l’Église',
				body: 'Choisissez un plan, annoncez-le le dimanche, et lisez le même chapitre ensemble toute la semaine. Les petits groupes reprennent la conversation en milieu de semaine.'
			},
			{
				title: 'Un livre pour vos petits groupes',
				body: 'Choisissez un classique pour le trimestre. Il ne coûte rien : personne n’est laissé de côté faute d’exemplaire.'
			},
			{
				title: 'Aider les nouveaux croyants à grandir',
				body: 'Commencez avec des livres clairs et chaleureux comme Le chemin vers Dieu de Moody et Tout par grâce de Spurgeon, puis un court plan de lecture.'
			},
			{
				title: 'Les enfants et les jeunes aussi',
				body: 'Des éditions pour jeunes lecteurs racontent les grands classiques aux enfants et aux adolescents : l’école du dimanche et le groupe de jeunes lisent les mêmes histoires, chacun à son niveau.'
			}
		],
		shelves: [
			{
				title: 'Pour toute l’assemblée',
				note: 'Des classiques qui nourrissent les Églises depuis des générations.',
				picks: [
					'school-of-prayer',
					'the-way-to-god',
					'all-of-grace',
					'pilgrims-progress',
					'absolute-surrender',
					'the-imitation-of-christ',
					'power-through-prayer'
				]
			},
			{
				title: 'Pour les pasteurs et les responsables',
				note: 'Pour le bureau : le soin des âmes, la prédication et la prière du serviteur.',
				picks: [
					'the-reformed-pastor',
					'men-who-tended-the-flock-2',
					'how-to-bring-men-to-christ',
					'key-teachings-of-richard-baxter',
					'men-of-prayer-2',
					'rise-up-men-of-god-2',
					'the-fundamental-doctrines-of-the-christian-faith'
				]
			},
			{
				title: 'Pour l’école du dimanche et les jeunes',
				note: 'Les mêmes classiques, racontés aux enfants et aux adolescents.',
				picks: [
					'pilgrims-progress-children',
					'brave-for-god',
					'the-life-of-trust-children',
					'all-of-grace-teens',
					'rooted-1',
					'brave-for-god-2',
					'pilgrims-progress-teens'
				]
			}
		],
		plans: [
			'school-of-prayer-31-days',
			'deeper-life-in-christ',
			'humility-12-days',
			'praying-men',
			'power-from-on-high'
		],
		authors: [
			'charles-h-spurgeon',
			'dwight-l-moody',
			'andrew-murray',
			'richard-baxter',
			'john-wesley',
			'george-whitefield',
			'e-m-bounds'
		],
		series: [PRAYER_SPIRIT_SERIES],
		invite: {
			text: 'Notre Église lit ensemble les grands classiques chrétiens sur Ochorus : livres, sermons et plans de lecture gratuits sur téléphone, sans publicité ni inscription.',
			href: '/plans'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{ q: 'Nos membres doivent-ils créer un compte ?', a: ACCOUNT_ANSWER },
			{
				q: 'Quels auteurs trouve-t-on dans la bibliothèque ?',
				a: 'La bibliothèque traverse l’histoire de l’Église : des Pères comme Clément de Rome, Ignace d’Antioche, Athanase et saint Augustin, des puritains comme Owen, Baxter et Sibbes, les prédicateurs des réveils, des missionnaires comme Hudson Taylor et Amy Carmichael, et des voix du réveil d’Afrique de l’Est.'
			},
			{
				q: 'Tous les livres existent-ils en français ?',
				a: 'Pas encore. La bibliothèque française grandit au fil des mois ; chaque livre publié en français est une édition complète, et certains ouvrages n’existent pour l’instant qu’en anglais.'
			},
			{
				q: 'Comment notre Église peut-elle soutenir l’œuvre ?',
				a: 'En plus de la bibliothèque gratuite, Ochorus imprime des livres et les offre lors de conférences pastorales, dans des Églises, des écoles et des prisons d’Afrique de l’Est. Si votre Église souhaite y prendre part, écrivez-nous.'
			}
		],
		closeHeading: 'Offrez les classiques à votre assemblée',
		closeBody:
			'Commencez par un plan de lecture que chacun peut suivre, ou parcourez la bibliothèque et choisissez un livre à lire ensemble.'
	},
	{
		slug: 'pastors',
		title: 'Des classiques gratuits pour les pasteurs et les prédicateurs',
		lead: 'Les grands prédicateurs sur la prédication, la prière et le soin des âmes, et leurs sermons, gratuits sur téléphone ou ordinateur. Le pasteur réformé de Baxter, les sermons de Whitefield, d’Edwards et de Wesley : pour le bureau, et pour votre propre âme.',
		seoTitle: 'Livres chrétiens gratuits pour les pasteurs',
		seoDescription:
			'Classiques gratuits sur la prédication, la prière et le soin pastoral, et sermons de Spurgeon, Whitefield, Edwards et Wesley. Sans inscription.',
		primary: { href: '#shelves', label: 'Des livres pour le bureau' },
		secondary: { href: '/sermons', label: 'Lire les sermons' },
		pointsHeading: 'Pourquoi les pasteurs utilisent Ochorus',
		points: [
			{
				icon: 'mic',
				title: 'Des sermons dont on apprend',
				body: 'Des sermons de Spurgeon, Whitefield, Edwards, Wesley, Moody et d’autres, chacun avec son texte. Voyez comment les grands prédicateurs ouvraient un passage et l’appliquaient.',
				link: { href: '/sermons', label: 'Lire les sermons' }
			},
			{
				icon: 'search',
				title: 'Qui a prêché sur votre texte',
				body: 'Cherchez un passage de l’Écriture et voyez les sermons et les livres qui le traitent : une manière simple d’entendre des voix anciennes sur le texte que vous préparez.',
				link: { href: '/scripture', label: 'Chercher par passage' }
			},
			{
				icon: 'book',
				title: 'Des classiques sur le ministère',
				body: 'Baxter sur le soin du troupeau, Torrey sur l’évangélisation personnelle, Finney sur le réveil : des livres sur lesquels des pasteurs se forment depuis des siècles.',
				link: { href: '#shelves', label: 'Voir les livres' }
			},
			{
				icon: 'heart',
				title: 'D’abord pour votre âme',
				body: 'E. M. Bounds écrivait que le prédicateur se forme dans le secret de la prière. Des plans de lecture sur la prière et la vie profonde vous donnent une courte lecture par jour.',
				link: { href: '/plans', label: 'Voir les plans de lecture' }
			}
		],
		ideasHeading: 'Des idées pour votre ministère',
		ideas: [
			{
				title: 'À côté de vos commentaires',
				body: 'Quand vous préparez un texte, lisez comment Whitefield ou Edwards l’ont prêché. Les sermons anciens voient ce que les commentaires récents laissent passer.'
			},
			{
				title: 'Un livre pour vos anciens',
				body: 'Lisez Le pasteur réformé ou Des hommes qui ont pris soin du troupeau avec vos anciens, un chapitre avant chaque réunion.'
			},
			{
				title: 'Former les futurs prédicateurs',
				body: 'Donnez-leur les classiques du ministère, gratuitement, sans rien à acheter.'
			},
			{
				title: 'Prolonger votre prédication',
				body: 'Vous prêchez sur un thème ? Partagez un plan de lecture ou un sermon pour que l’assemblée continue de lire pendant la semaine.'
			}
		],
		shelves: [
			{
				title: 'Pour le bureau',
				note: 'Le ministère, par ceux qui l’ont exercé.',
				picks: [
					'the-reformed-pastor',
					'men-who-tended-the-flock-2',
					'key-teachings-of-richard-baxter',
					'how-to-bring-men-to-christ',
					'revival-lectures',
					'the-fundamental-doctrines-of-the-christian-faith',
					'rise-up-men-of-god-2'
				]
			},
			{
				title: 'Prédication et théologie',
				note: 'Les sermons et les écrits des grands prédicateurs.',
				picks: [
					'selected-sermons-whitefield',
					'selected-sermons-edwards',
					'sermons-on-several-occasions',
					'till-he-come',
					'gleanings-among-the-sheaves',
					'religious-affections',
					'freedom-of-the-will'
				]
			},
			{
				title: 'Pour l’âme du pasteur',
				note: 'La prière, l’humilité et la vie cachée.',
				picks: [
					'power-through-prayer',
					'prayer-and-praying-men',
					'ministry-of-intercession',
					'humility-2',
					'men-of-prayer-2',
					'a-serious-call',
					'the-imitation-of-christ'
				]
			}
		],
		plans: ['praying-men', 'the-puritan-heart', 'deeper-life-in-christ', 'humility-12-days', 'school-of-prayer-31-days'],
		authors: [
			'charles-h-spurgeon',
			'richard-baxter',
			'george-whitefield',
			'jonathan-edwards',
			'john-wesley',
			'e-m-bounds',
			'charles-finney'
		],
		series: [
			{
				title: 'Six sermons qui ont marqué l’Église',
				note: 'Des sermons dont les prédicateurs apprennent encore : un par semaine, lu chez soi et discuté avec vos anciens.',
				picks: [
					'the-lord-our-righteousness',
					'the-excellency-of-christ',
					'god-glorified-in-mans-dependence',
					'christ-the-believers-wisdom',
					'catholic-spirit',
					'the-impressions-of-natural-men',
					'walking-with-god',
					'the-appearing-of-the-grace-of-god'
				]
			}
		],
		invite: {
			text: 'Des classiques gratuits sur la prédication, la prière et le soin des âmes, et les sermons des grands prédicateurs, sur Ochorus. Sans inscription.',
			href: '/sermons'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{
				q: 'Puis-je citer ces sermons et ces livres dans mes prédications ?',
				a: 'Oui. Les livres et les sermons classiques appartiennent au domaine public : vous pouvez les citer librement. Les Ochorus Originals sont des œuvres nouvelles ; écrivez-nous avant de les reproduire longuement.'
			},
			{
				q: 'Puis-je trouver des sermons sur un passage précis ?',
				a: 'Oui. Cherchez par référence biblique pour voir les sermons et les livres qui traitent un passage. Chaque page de sermon indique aussi les passages qu’il commente.'
			}
		],
		closeHeading: 'À l’école des grands prédicateurs',
		closeBody: 'Commencez par un livre pour le bureau, ou lisez comment Whitefield et Edwards ont prêché.'
	},
	{
		slug: 'small-groups',
		title: 'Des livres gratuits pour votre petit groupe ou votre étude biblique',
		lead: 'Choisissez un classique pour le trimestre : chacun dans le groupe peut le lire gratuitement sur son propre téléphone. La prière, la sainteté, la grâce et la vie de foi, avec Murray, Bounds, Hannah Whitall Smith, Moody et bien d’autres.',
		seoTitle: 'Livres gratuits pour petits groupes et études bibliques',
		seoDescription:
			'Classiques chrétiens, sermons et plans de lecture gratuits pour petits groupes et études bibliques. Chacun lit le même livre sur son téléphone, sans compte.',
		primary: { href: '#plans', label: 'Choisir un plan pour le groupe' },
		secondary: { href: '#series', label: 'Sermons avec questions d’étude' },
		pointsHeading: 'Pourquoi les petits groupes utilisent Ochorus',
		points: [
			{
				icon: 'users',
				title: 'Le livre pour tout le monde',
				body: 'Chaque livre est gratuit : personne n’est laissé de côté pour le prix d’un exemplaire. Envoyez un lien au groupe, et chacun peut commencer à lire le soir même.',
				link: { href: '/books', label: 'Parcourir les livres' }
			},
			{
				icon: 'calendar',
				title: 'Un rythme que tout le groupe peut tenir',
				body: 'Les plans de lecture proposent une courte lecture par jour : le groupe arrive à la rencontre en ayant lu les mêmes chapitres.',
				link: { href: '/plans', label: 'Voir les plans de lecture' }
			},
			{
				icon: 'mic',
				title: 'Des sermons pour une soirée',
				body: 'Un sermon de Spurgeon, Moody ou Wesley se lit dans la semaine et se discute en une heure, et beaucoup sont accompagnés de questions d’étude.',
				link: { href: '/sermons', label: 'Lire les sermons' }
			},
			{
				icon: 'tag',
				title: 'Trouver un livre par thème',
				body: 'Les thèmes rassemblent livres et sermons sur la prière, la souffrance, la sainteté, le Saint-Esprit et bien d’autres sujets : choisissez une étude qui rejoint le groupe là où il en est.',
				link: { href: '/topics', label: 'Parcourir les thèmes' }
			}
		],
		ideasHeading: 'Des idées pour votre groupe',
		ideas: [
			{
				title: 'Un livre par trimestre',
				body: 'Choisissez un classique, lisez un ou deux chapitres par semaine, et consacrez la rencontre à ce qui a touché chacun.'
			},
			{
				title: 'Un sermon par semaine',
				body: 'Lisez un sermon avant de vous retrouver, et laissez ses questions d’étude ouvrir la conversation.'
			},
			{
				title: 'Lire ensemble avec un plan',
				body: 'Commencez un plan de lecture le même jour, et reprenez ensemble les lectures de la semaine quand vous vous retrouvez.'
			},
			{
				title: 'Rencontrer les auteurs',
				body: 'Beaucoup d’auteurs ont une biographie complète : le groupe peut découvrir l’histoire qui se cache derrière un livre avant de le lire.'
			}
		],
		shelves: [
			{
				title: 'Des livres courts pour un trimestre',
				note: 'Un ou deux chapitres par semaine, et chaque fois une bonne conversation.',
				picks: [
					'humility-2',
					'absolute-surrender',
					'the-christians-secret-of-a-happy-life-4',
					'true-vine',
					'the-god-of-all-comfort',
					'waiting-on-god',
					'holy-in-christ',
					'jesus-himself-2'
				]
			},
			{
				title: 'Pour un groupe qui veut prier',
				note: 'Lire ensemble sur la prière, puis prier.',
				picks: [
					'school-of-prayer',
					'power-through-prayer',
					'prevailing-prayer',
					'ministry-of-intercession',
					'spurgeon-on-prayer',
					'the-inner-chamber',
					'necessity-of-prayer'
				]
			},
			{
				title: 'Des vies à lire ensemble',
				note: 'Des histoires vraies qui donnent au groupe matière à parler.',
				picks: [
					'men-who-moved-heaven',
					'women-who-moved-heaven-2',
					'watchman-nee-a-life',
					'men-and-women-who-gave-everything-2',
					'tukutendereza',
					'things-as-they-are',
					'a-brand-plucked-from-the-fire'
				]
			}
		],
		plans: [
			'praying-men',
			'the-puritan-heart',
			'deeper-life-in-christ',
			'the-inner-chamber-month',
			'humility-12-days'
		],
		authors: [
			'andrew-murray',
			'e-m-bounds',
			'hannah-whitall-smith',
			'dwight-l-moody',
			'george-muller',
			'john-wesley',
			'a-w-tozer'
		],
		series: [PRAYER_SPIRIT_SERIES, CHRIST_GRACE_SERIES],
		invite: {
			text: 'Le prochain livre de notre groupe est gratuit sur Ochorus. Lisez-le sur votre téléphone, sans inscription, et nous en parlerons à la rencontre.',
			href: '/books'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{ q: 'Chacun dans le groupe doit-il avoir un compte ?', a: ACCOUNT_ANSWER },
			{
				q: 'Y a-t-il des questions pour la discussion ?',
				a: 'Beaucoup de sermons sont accompagnés de questions d’étude et de leurs réponses, tirées du sermon lui-même. Pour les livres, un plan de lecture donne au groupe un rythme commun, et les chapitres sont assez courts pour en parler ensemble.'
			},
			{
				q: 'Peut-on lire sans téléphone ?',
				a: 'Oui. Ochorus fonctionne aussi sur n’importe quel ordinateur ou tablette.'
			}
		],
		closeHeading: 'Choisissez le prochain livre de votre groupe',
		closeBody: 'Commencez par un plan de lecture, ou parcourez la bibliothèque et choisissez un classique à lire ensemble.'
	},
	{
		slug: 'new-believers',
		title: 'Des livres gratuits pour les nouveaux croyants et ceux qui les accompagnent',
		lead: 'Des premiers livres clairs et chaleureux, de courts plans de lecture et six semaines de sermons sur les fondements de la foi, gratuits sur téléphone. Donnez un seul lien à celui qui vient de venir à Christ, ou lisez avec lui.',
		seoTitle: 'Livres chrétiens gratuits pour nouveaux croyants',
		seoDescription:
			'Premiers livres pour nouveaux chrétiens, plans de lecture et six semaines de sermons sur les fondements, par Moody, Spurgeon et Torrey. Sans inscription.',
		primary: { href: '#series', label: 'Six semaines pour bien commencer' },
		secondary: { href: '#shelves', label: 'Premiers livres à lire' },
		pointsHeading: 'Pourquoi c’est une aide pour qui commence',
		points: [
			{
				icon: 'book',
				title: 'Des premiers livres clairs',
				body: 'Le chemin vers Dieu de Moody et Tout par grâce de Spurgeon ont été écrits pour ceux qui font leurs premiers pas. Ils sont courts, simples et pleins de l’Évangile.',
				link: { href: '#shelves', label: 'Voir les premiers livres' }
			},
			{
				icon: 'mic',
				title: 'Six semaines sur l’essentiel',
				body: 'Des sermons sur la nouvelle naissance, la grâce, la foi et le repos en Christ, chacun avec des questions d’étude et leurs réponses, à reprendre ensemble.',
				link: { href: '#series', label: 'Voir les six semaines' }
			},
			{
				icon: 'calendar',
				title: 'Une courte lecture par jour',
				body: 'Les plans de lecture donnent une courte lecture chaque jour : personne n’a à se demander par où commencer.',
				link: { href: '/plans', label: 'Voir les plans de lecture' }
			},
			{
				icon: 'users',
				title: 'Lire à ses côtés',
				body: 'Commencez un plan le même jour et vous lisez la même page. Aucun compte, et rien n’est collecté sur personne.',
				link: { href: '/plans', label: 'Lire ensemble' }
			}
		],
		ideasHeading: 'Des idées pour accompagner',
		ideas: [
			{
				title: 'Un lien, la semaine même',
				body: 'Envoyez à un nouveau croyant la page Nouveau dans la foi la semaine où il vient à la foi : un premier livre, un court plan quotidien et des réponses simples, écrits pour lui. Cela ne coûte rien, et il peut commencer le soir même.'
			},
			{
				title: 'Lire côte à côte',
				body: 'Commencez un plan le même jour et retrouvez-vous chaque semaine pour parler de ce que vous avez lu.'
			},
			{
				title: 'Un parcours pour nouveaux membres',
				body: 'Utilisez les six semaines de sermons comme un court parcours avant le baptême, un sermon et ses questions par semaine.'
			},
			{
				title: 'Des vies transformées',
				body: 'Bunyan, Augustin et Amanda Smith racontent comment ils sont venus à la foi : le nouveau chrétien découvre qu’il n’est pas le premier à lutter.'
			}
		],
		shelves: [
			{
				title: 'Premiers livres',
				note: 'Courts, simples et pleins de l’Évangile.',
				picks: [
					'the-way-to-god',
					'all-of-grace',
					'around-the-wicket-gate',
					'how-to-succeed-in-the-christian-life',
					'the-fundamental-doctrines-of-the-christian-faith',
					'the-christians-secret-of-a-happy-life-4',
					'a-call-to-the-unconverted'
				]
			},
			{
				title: 'Des vies transformées',
				note: 'Comment d’autres sont venus à la foi, avec leurs propres mots.',
				picks: [
					'grace-abounding',
					'confessions',
					'pilgrims-progress',
					'amanda-smith-autobiography',
					'the-life-of-trust',
					'a-brand-plucked-from-the-fire',
					'religious-experience-and-journal'
				]
			},
			{
				title: 'En termes simples',
				note: 'Les mêmes livres, racontés en langage simple.',
				picks: [
					'the-way-to-god-teens',
					'all-of-grace-teens',
					'how-to-succeed-in-the-christian-life-teens',
					'pilgrims-progress-teens',
					'grace-abounding-teens',
					'confessions-teens',
					'the-practice-of-the-presence-of-god-teens'
				]
			}
		],
		plans: ['first-steps-for-teens', 'faith-in-the-fire', 'deeper-life-in-christ', 'humility-12-days', 'school-of-prayer-31-days'],
		authors: [
			'dwight-l-moody',
			'charles-h-spurgeon',
			'r-a-torrey',
			'john-bunyan',
			'augustine-of-hippo',
			'andrew-murray',
			'amanda-berry-smith'
		],
		series: [
			{
				title: 'Six semaines pour bien commencer',
				note: 'La nouvelle naissance, la grâce, la foi et le repos en Christ : un sermon par semaine, lu chez soi et discuté ensemble.',
				picks: [
					'the-new-birth',
					'the-dying-thief',
					'behold-the-lamb-of-god',
					'the-appearing-of-the-grace-of-god',
					'every-mans-need-of-a-refuge',
					'the-gift-of-faith',
					'rest',
					'the-lord-our-righteousness'
				]
			}
		],
		invite: {
			text: 'Nouveau dans la foi ? Ochorus propose des premiers livres gratuits et un court plan de lecture quotidien pour vos premières semaines, sur n’importe quel téléphone. Sans inscription.',
			// La page écrite pour le nouveau croyant lui-même ($lib/newFaith).
			href: '/new'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{
				q: 'Par où commencer ?',
				a: 'La plupart commencent par Le chemin vers Dieu de D. L. Moody ou Tout par grâce de C. H. Spurgeon, puis les six semaines de sermons de cette page.'
			},
			{ q: 'Faut-il créer un compte ?', a: ACCOUNT_ANSWER },
			{
				q: 'Ces livres sont-ils difficiles à lire ?',
				a: 'Certains classiques sont d’une langue ancienne. Beaucoup existent aussi en éditions pour ados, qui les racontent avec des mots simples et conviennent à tout adulte.'
			}
		],
		closeHeading: 'Aidez quelqu’un à faire ses premiers pas',
		closeBody: 'Envoyez-lui un premier livre, ou commencez les six semaines ensemble cette semaine.'
	},
	{
		slug: 'evangelism',
		title: 'Des livres gratuits pour l’évangélisation',
		lead: 'Moody, Spurgeon, Torrey et Whitefield sur la manière d’amener d’autres à Christ, et les livres courts et chaleureux qu’ils ont écrits pour ceux qui cherchent, gratuits à partager par un lien ou un code QR.',
		seoTitle: 'Livres chrétiens gratuits pour l’évangélisation',
		seoDescription:
			'Des livres d’Évangile gratuits à offrir et des classiques sur l’évangélisation de Moody, Spurgeon et Torrey, à partager par un lien. Sans inscription.',
		primary: { href: '#shelves', label: 'Des livres à offrir' },
		secondary: { href: '#series', label: 'Six sermons d’Évangile' },
		pointsHeading: 'Pourquoi les équipes d’évangélisation utilisent Ochorus',
		points: [
			{
				icon: 'share',
				title: 'Un livre à offrir, pour rien',
				body: 'Le chemin vers Dieu et Tout par grâce ont été écrits pour ceux qui ne sont pas encore chrétiens. Partagez-les par un lien ou un code QR : le lecteur n’a besoin d’aucun compte.',
				link: { href: '#shelves', label: 'Voir les livres' }
			},
			{
				icon: 'book',
				title: 'Former l’équipe',
				body: 'Comment amener les hommes à Christ de Torrey est un manuel pratique d’évangélisation personnelle, lu par des générations d’évangélistes.',
				link: { href: '#shelves', label: 'Des livres pour l’équipe' }
			},
			{
				icon: 'mic',
				title: 'Six sermons d’Évangile',
				body: 'Des sermons qui ont appelé à Christ, avec des questions d’étude, à lire en équipe ou avec quelqu’un qui cherche.',
				link: { href: '#series', label: 'Voir les six semaines' }
			}
		],
		ideasHeading: 'Des idées pour l’évangélisation',
		ideas: [
			{
				title: 'Un code QR sur la table',
				body: 'Imprimez le code QR du Chemin vers Dieu sur une carte, pour votre stand, votre soirée ou votre café.'
			},
			{
				title: 'Former l’équipe',
				body: 'Lisez ensemble Comment amener les hommes à Christ avant une mission, un chapitre par semaine.'
			},
			{
				title: 'Faire suivre la même semaine',
				body: 'Envoyez un lien vers un livre à celui qui s’est montré intéressé, pour que la conversation continue.'
			}
		],
		shelves: [
			{
				title: 'Des livres à offrir',
				note: 'Courts, chaleureux, écrits pour ceux qui cherchent.',
				picks: [
					'the-way-to-god',
					'all-of-grace',
					'around-the-wicket-gate',
					'a-call-to-the-unconverted',
					'grace-abounding',
					'pilgrims-progress',
					'how-to-succeed-in-the-christian-life'
				]
			},
			{
				title: 'Pour l’évangéliste',
				note: 'Des manuels et des vies de ceux qui ont atteint les autres.',
				picks: [
					'how-to-bring-men-to-christ',
					'revival-lectures',
					'selected-sermons-whitefield',
					'sermons-on-several-occasions',
					'life-and-diary-of-david-brainerd',
					'men-and-women-who-gave-everything-2',
					'the-fundamental-doctrines-of-the-christian-faith'
				]
			},
			{
				title: 'En termes simples',
				note: 'Des récits à offrir à des lecteurs de tout âge.',
				picks: [
					'the-way-to-god-teens',
					'all-of-grace-teens',
					'pilgrims-progress-teens',
					'grace-abounding-teens',
					'how-to-succeed-in-the-christian-life-teens',
					'the-pursuit-of-god-teens',
					'confessions-teens'
				]
			}
		],
		plans: ['faith-in-the-fire', 'deeper-life-in-christ', 'praying-men', 'first-steps-for-teens'],
		authors: [
			'dwight-l-moody',
			'charles-h-spurgeon',
			'r-a-torrey',
			'george-whitefield',
			'charles-finney',
			'richard-baxter',
			'john-wesley'
		],
		series: [CHRIST_GRACE_SERIES],
		invite: {
			text: 'Un livre gratuit qui explique la bonne nouvelle de Jésus, sur n’importe quel téléphone et sans inscription : Le chemin vers Dieu de D. L. Moody, sur Ochorus.',
			href: '/books/the-way-to-god'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{
				q: 'La personne à qui nous l’envoyons doit-elle créer un compte ?',
				a: 'Non. Chacun peut ouvrir le lien et lire, sans rien remplir.'
			},
			{
				q: 'Pouvons-nous imprimer des livres à offrir ?',
				a: 'Écrivez-nous d’abord : nous serons heureux d’en parler.'
			}
		],
		closeHeading: 'Offrez la bonne nouvelle à lire',
		closeBody: 'Partagez un livre par un lien ou un code QR, ou formez votre équipe avec les classiques de l’évangélisation.'
	},
	{
		slug: 'prayer-groups',
		title: 'Des classiques gratuits pour les groupes de prière',
		lead: 'Andrew Murray, E. M. Bounds, George Müller et Spurgeon sur la prière : les grands livres sur la prière et les récits de prières exaucées, gratuits sur téléphone, avec des plans et des sermons pour prier ensemble.',
		seoTitle: 'Livres chrétiens gratuits sur la prière',
		seoDescription:
			'Classiques gratuits sur la prière d’Andrew Murray, E. M. Bounds, George Müller et Spurgeon, avec des plans de lecture et des sermons pour les groupes de prière.',
		primary: { href: '#plans', label: 'Prier avec un plan' },
		secondary: { href: '#series', label: 'Six semaines sur la prière' },
		pointsHeading: 'Pourquoi les groupes de prière utilisent Ochorus',
		points: [
			{
				icon: 'book',
				title: 'Les grands livres sur la prière',
				body: 'À l’école de la prière avec Christ, La puissance par la prière, Le ministère de l’intercession : des livres lus par ceux qui prient depuis des générations.',
				link: { href: '#shelves', label: 'Voir les livres' }
			},
			{
				icon: 'sparkle',
				title: 'Des prières exaucées',
				body: 'George Müller a tenu le registre des réponses à ses prières pour les orphelins dont il avait la charge. Des hommes qui ont ébranlé le ciel en raconte d’autres.',
				link: { href: '#shelves', label: 'Lire les récits' }
			},
			{
				icon: 'mic',
				title: 'Six semaines sur la prière',
				body: 'Un sermon par semaine sur la prière et la vie dans l’Esprit, avec des questions d’étude et leurs réponses.',
				link: { href: '#series', label: 'Voir les six semaines' }
			}
		],
		ideasHeading: 'Des idées pour votre groupe',
		ideas: [
			{
				title: 'Lire, puis prier',
				body: 'Ouvrez la rencontre par une courte lecture du plan du jour, puis priez à partir d’elle.'
			},
			{
				title: 'Un mois à l’école de la prière',
				body: 'Suivez ensemble le plan de 31 jours d’Andrew Murray, une leçon par jour, et retrouvez-vous chaque semaine.'
			},
			{
				title: 'Des récits pour la foi',
				body: 'Lisez à voix haute une réponse à la prière tirée de Müller avant de commencer.'
			}
		],
		shelves: [
			{
				title: 'Les classiques de la prière',
				note: 'Des livres lus par ceux qui prient depuis des générations.',
				picks: [
					'school-of-prayer',
					'power-through-prayer',
					'necessity-of-prayer',
					'essentials-of-prayer',
					'purpose-in-prayer',
					'prayer-and-praying-men',
					'prevailing-prayer'
				]
			},
			{
				title: 'Des prières exaucées',
				note: 'Des hommes et des femmes qui ont prié.',
				picks: [
					'answers-to-prayer',
					'men-who-moved-heaven',
					'women-who-moved-heaven-2',
					'men-of-prayer-2',
					'george-muller-of-bristol',
					'spurgeon-on-prayer',
					'a-retrospect'
				]
			},
			{
				title: 'La vie intérieure de la prière',
				note: 'La prière comme communion avec Dieu.',
				picks: [
					'ministry-of-intercession',
					'the-inner-chamber',
					'waiting-on-god',
					'prayer-the-pulse-of-life',
					'the-practice-of-the-presence-of-god-teens',
					'the-masters-indwelling',
					'true-vine'
				]
			}
		],
		plans: ['school-of-prayer-31-days', 'the-inner-chamber-month', 'praying-men', 'humility-12-days', 'deeper-life-in-christ'],
		authors: [
			'andrew-murray',
			'e-m-bounds',
			'george-muller',
			'charles-h-spurgeon',
			'charles-finney',
			'dwight-l-moody',
			'hannah-buyinza'
		],
		series: [PRAYER_SPIRIT_SERIES],
		invite: {
			text: 'Notre groupe de prière lit ensemble les grands livres sur la prière sur Ochorus : Murray, Bounds, Müller et Spurgeon, gratuits sur téléphone.',
			href: '/plans'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{
				q: 'Par où commencer ?',
				a: 'Beaucoup commencent par À l’école de la prière avec Christ d’Andrew Murray, en plan de lecture de 31 jours, ou par La puissance par la prière d’E. M. Bounds.'
			},
			{
				q: 'Pouvons-nous lire la même chose le même jour ?',
				a: 'Oui. Commencez un plan de lecture ensemble et partagez le lien : chacun en est à la même lecture du jour. Personne n’a besoin de compte.'
			}
		],
		closeHeading: 'Apprenez à prier avec les grands intercesseurs',
		closeBody: 'Commencez ensemble un plan sur la prière, ou lisez un récit de prière exaucée avant votre prochaine rencontre.'
	},
	{
		slug: 'womens-ministry',
		title: 'Des classiques chrétiens gratuits pour les ministères féminins',
		lead: 'Amanda Smith, Hannah Whitall Smith, Catherine Booth, Susanna Wesley et Amy Carmichael : des femmes qui ont prêché, écrit, prié et donné leur vie, avec leurs livres et des plans de lecture, gratuits sur téléphone.',
		seoTitle: 'Livres chrétiens gratuits pour les femmes',
		seoDescription:
			'Classiques chrétiens et plans de lecture gratuits pour les groupes de femmes : des femmes de foi, de Susanna Wesley à Amy Carmichael. Sans inscription.',
		primary: { href: '#shelves', label: 'Des livres à lire ensemble' },
		secondary: { href: '/plans', label: 'Voir les plans de lecture' },
		pointsHeading: 'Pourquoi les groupes de femmes utilisent Ochorus',
		points: [
			{
				icon: 'heart',
				title: 'Des femmes qui l’ont vécu',
				body: 'Les récits de femmes qui ont prêché, soigné, recueilli des enfants et traversé l’épreuve : Amanda Smith, Julia Foote, Jarena Lee et Susanna Wesley.',
				link: { href: '#shelves', label: 'Voir les livres' }
			},
			{
				icon: 'book',
				title: 'Pour chaque jour',
				body: 'Revêtue de force et de dignité et Filles du Roi donnent une courte lecture par jour, pour les femmes et pour les jeunes filles.',
				link: { href: '#shelves', label: 'Voir les dévotions' }
			},
			{
				icon: 'users',
				title: 'Gratuit pour tout le groupe',
				body: 'Personne n’a besoin d’acheter un exemplaire ni de créer un compte. Partagez un seul lien : chacune peut commencer le jour même.',
				link: { href: '/books', label: 'Parcourir les livres' }
			}
		],
		ideasHeading: 'Des idées pour votre groupe',
		ideas: [
			{
				title: 'Un livre pour le trimestre',
				body: 'Lisez ensemble Le secret d’une vie chrétienne heureuse, un chapitre par semaine.'
			},
			{
				title: 'Une vie par mois',
				body: 'Lisez chaque mois la vie d’une femme de foi, et parlez de ce que son histoire vous demande.'
			},
			{
				title: 'Mères et filles',
				body: 'Lisez Filles du Roi avec votre fille ou une jeune femme que vous accompagnez, la même lecture chaque jour.'
			}
		],
		shelves: [
			{
				title: 'Des femmes qui ont écrit et prêché',
				note: 'Avec leurs propres mots.',
				picks: [
					'the-christians-secret-of-a-happy-life-4',
					'amanda-smith-autobiography',
					'godliness',
					'a-brand-plucked-from-the-fire',
					'religious-experience-and-journal',
					'things-as-they-are',
					'the-god-of-all-comfort'
				]
			},
			{
				title: 'Pour chaque jour',
				note: 'De courtes lectures et des vies de foi.',
				picks: [
					'clothed-with-strength-and-dignity',
					'daughters-of-the-king-2',
					'women-who-moved-heaven-2',
					'susanna-wesley-clarke',
					'prayer-the-pulse-of-life',
					'the-unselfishness-of-god',
					'he-holds-my-tomorrows'
				]
			},
			{
				title: 'Pour les jeunes filles',
				note: 'Les mêmes vies, racontées aux adolescentes.',
				picks: [
					'amy-carmichael-a-life-teens',
					'elisabeth-elliot-a-life-teens',
					'mary-slessor-a-life-teens',
					'pandita-ramabai-a-life-teens',
					'corrie-ten-boom-a-life-teens',
					'amanda-smith-autobiography-teens',
					'the-practice-of-the-presence-of-god-teens'
				]
			}
		],
		plans: ['deeper-life-in-christ', 'the-inner-chamber-month', 'school-of-prayer-31-days', 'humility-12-days', 'growing-in-wisdom-18-days'],
		authors: [
			'amanda-berry-smith',
			'hannah-whitall-smith',
			'catherine-booth',
			'susanna-wesley',
			'amy-carmichael',
			'julia-foote',
			'jarena-lee'
		],
		invite: {
			text: 'Notre groupe de femmes lit les vies et les écrits de femmes de foi sur Ochorus : livres et plans de lecture gratuits sur téléphone, sans inscription.',
			href: '/books'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{ q: 'Faut-il créer un compte ?', a: ACCOUNT_ANSWER },
			{
				q: 'Y a-t-il quelque chose pour les adolescentes ?',
				a: 'Oui. Filles du Roi est un recueil de dévotions pour les jeunes filles, et les vies d’Amy Carmichael, de Mary Slessor et de Corrie ten Boom existent en éditions pour ados.'
			}
		],
		closeHeading: 'Lisez avec celles qui nous ont précédées',
		closeBody: 'Choisissez un livre à lire ensemble, ou l’histoire d’une femme de foi pour ce mois-ci.'
	},
	{
		slug: 'mens-ministry',
		title: 'Des classiques chrétiens gratuits pour les groupes d’hommes',
		lead: 'Hudson Taylor, George Müller, David Brainerd et les hommes de prière des réveils : des vies qui appellent les hommes à la foi, à la prière et au courage, avec des livres et des plans de lecture gratuits sur téléphone.',
		seoTitle: 'Livres chrétiens gratuits pour les hommes',
		seoDescription:
			'Classiques chrétiens et plans de lecture gratuits pour les groupes d’hommes : des vies de courage et des livres sur la prière et la sainteté.',
		primary: { href: '#shelves', label: 'Des livres pour les hommes' },
		secondary: { href: '#series', label: 'Six semaines ensemble' },
		pointsHeading: 'Pourquoi les groupes d’hommes utilisent Ochorus',
		points: [
			{
				icon: 'heart',
				title: 'Des vies qui élèvent',
				body: 'Müller a nourri des milliers d’orphelins par la prière, Hudson Taylor a tout quitté pour la Chine et Watchman Nee est mort en prison. Leurs histoires sont racontées en entier.',
				link: { href: '#shelves', label: 'Voir les livres' }
			},
			{
				icon: 'mic',
				title: 'Six semaines ensemble',
				body: 'Un sermon par semaine sur Christ et sa grâce, avec des questions d’étude et leurs réponses, à reprendre quand vous vous retrouvez.',
				link: { href: '#series', label: 'Voir les six semaines' }
			},
			{
				icon: 'book',
				title: 'Gratuit, sans inscription',
				body: 'Personne n’a besoin d’acheter un exemplaire ni de créer un compte. Partagez un seul lien dans le groupe.',
				link: { href: '/books', label: 'Parcourir les livres' }
			}
		],
		ideasHeading: 'Des idées pour votre groupe',
		ideas: [
			{
				title: 'Un livre pour le petit-déjeuner',
				body: 'Lisez un chapitre de Levez-vous, hommes de Dieu avant chaque rencontre, et parlez-en autour d’un café.'
			},
			{
				title: 'Une vie par mois',
				body: 'Lisez chaque mois la vie d’un homme de foi : à quoi a-t-il renoncé, et qu’a-t-il reçu ?'
			},
			{
				title: 'Pères et fils',
				body: 'Lisez une même vie de courage avec votre fils, dans l’édition pour ados.'
			}
		],
		shelves: [
			{
				title: 'Pour les hommes',
				note: 'Des livres qui appellent les hommes à Christ et au courage.',
				picks: [
					'rise-up-men-of-god-2',
					'men-who-moved-heaven',
					'men-of-prayer-2',
					'men-who-tended-the-flock-2',
					'men-and-women-who-gave-everything-2',
					'mortification-of-sin',
					'prayer-and-praying-men'
				]
			},
			{
				title: 'Des vies données',
				note: 'Des hommes qui ont tout donné.',
				picks: [
					'a-retrospect',
					'the-life-of-trust',
					'george-muller-of-bristol',
					'life-and-diary-of-david-brainerd',
					'watchman-nee-a-life',
					'union-and-communion',
					'the-key-in-my-hand'
				]
			},
			{
				title: 'Pour les jeunes hommes',
				note: 'Les mêmes vies, racontées aux adolescents.',
				picks: [
					'c-t-studd-a-life-teens',
					'david-livingstone-a-life-teens',
					'john-hyde-a-life-teens',
					'samuel-ajayi-crowther-a-life-teens',
					'watchman-nee-a-life-teens',
					'c-s-lewis-a-life-teens',
					'life-and-diary-of-david-brainerd-teens'
				]
			}
		],
		plans: ['praying-men', 'the-puritan-heart', 'deeper-life-in-christ', 'faith-in-the-fire', 'humility-12-days'],
		authors: [
			'hudson-taylor',
			'george-muller',
			'e-m-bounds',
			'john-owen',
			'david-brainerd',
			'charles-h-spurgeon',
			'andrew-murray'
		],
		series: [CHRIST_GRACE_SERIES],
		invite: {
			text: 'Notre groupe d’hommes lit ensemble les grands classiques chrétiens sur Ochorus : livres et plans de lecture gratuits sur téléphone, sans inscription.',
			href: '/books'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{ q: 'Faut-il créer un compte ?', a: ACCOUNT_ANSWER },
			{
				q: 'Y a-t-il quelque chose pour les adolescents ?',
				a: 'Oui. Les vies de C. T. Studd, David Livingstone et C. S. Lewis existent en éditions pour ados.'
			}
		],
		closeHeading: 'Lisez avec ceux qui nous ont précédés',
		closeBody: 'Choisissez un livre à lire ensemble, ou l’histoire d’un homme de foi pour ce mois-ci.'
	},
	{
		slug: 'youth',
		title: 'Des livres gratuits que vos adolescents liront vraiment',
		lead: 'Les grands classiques racontés pour les adolescents, des histoires vraies de foi et de courage, et des méditations de trente jours écrites pour les jeunes. Gratuits sur leur propre téléphone, sans publicité et sans compte.',
		seoTitle: 'Livres chrétiens gratuits pour la pastorale des jeunes',
		seoDescription:
			'Livres chrétiens gratuits pour les groupes de jeunes : classiques racontés pour ados, histoires vraies et méditations de trente jours. Sans pub ni compte.',
		primary: { href: '/teens', label: 'Livres pour adolescents' },
		secondary: { href: '#plans', label: 'Des plans pour votre groupe' },
		pointsHeading: 'Pourquoi les responsables de jeunes utilisent Ochorus',
		points: [
			{
				icon: 'layers',
				title: 'Des classiques dans leurs mots',
				body: 'Le Voyage du pèlerin, Tout par grâce, Une vie de confiance et d’autres, racontés pour les adolescents sans rien perdre de ce qu’ils disent. Chacun renvoie au texte intégral pour aller plus loin.',
				link: { href: '/teens', label: 'Voir les éditions pour ados' }
			},
			{
				icon: 'heart',
				title: 'Des histoires vraies qui marquent',
				body: 'Hudson Taylor, George Müller, Amanda Smith et d’autres, racontés pour les adolescents : des hommes et des femmes qui ont fait confiance à Dieu quand cela leur coûtait.',
				link: { href: '/teens', label: 'Les rencontrer' }
			},
			{
				icon: 'calendar',
				title: 'Trente jours avec Dieu',
				body: 'Des méditations comme Enracinés et Filles du Roi donnent quelques minutes par jour pendant un mois, et les plans de lecture gardent tout un groupe sur la même page.',
				link: { href: '/plans', label: 'Voir les plans de lecture' }
			},
			{
				icon: 'download',
				title: 'Sur leur téléphone, même hors ligne',
				body: 'Tout fonctionne sur téléphone sans inscription, et un livre enregistré se lit même sans réseau : pour le bus, la marche ou le retour de camp.'
			}
		],
		ideasHeading: 'Des idées pour votre groupe de jeunes',
		ideas: [
			{
				title: 'Un défi de trente jours',
				body: 'Après une retraite ou un camp, lancez le groupe dans la même méditation, et faites le point chaque semaine.'
			},
			{
				title: 'Un livre pour le trimestre',
				body: 'Lisez ensemble une édition pour ados, un ou deux chapitres par semaine, et consacrez la rencontre aux questions qu’elle soulève.'
			},
			{
				title: 'Une soirée héros',
				body: 'Racontez chaque semaine une histoire vraie de foi, puis invitez le groupe à lire la suite à la maison.'
			},
			{
				title: 'De quoi accompagner un nouveau croyant',
				body: 'Envoyez à un jeune qui vient de croire le lien vers Tout par grâce pour ados et un court plan de lecture.'
			}
		],
		shelves: [
			{
				title: 'Les classiques racontés pour les adolescents',
				note: 'Les grands livres dans des mots d’ados, chacun relié au texte intégral.',
				picks: [
					'pilgrims-progress-teens',
					'all-of-grace-teens',
					'the-life-of-trust-teens',
					'a-retrospect-teens',
					'talks-to-the-farmer-teens',
					'amanda-smith-autobiography-teens',
					'around-the-wicket-gate'
				]
			},
			{
				title: 'Des histoires vraies',
				note: 'Des vies données à Dieu, pour les plus grands.',
				picks: [
					'watchman-nee-a-life',
					'men-and-women-who-gave-everything-2',
					'women-who-moved-heaven-2',
					'men-who-moved-heaven',
					'a-brand-plucked-from-the-fire',
					'tukutendereza',
					'life-experience-gospel-labours'
				]
			},
			{
				title: 'Quelques minutes avec Dieu chaque jour',
				note: 'Des méditations courtes, à lire seul sur son téléphone.',
				picks: [
					'rooted-1',
					'daughters-of-the-king-2',
					'growing-in-wisdom',
					'rooted-2',
					'rooted-3',
					'rooted-4',
					'cheque-book'
				]
			}
		],
		plans: [
			'first-steps-for-teens',
			'rooted-three-months-books-1-3',
			'growing-in-wisdom-18-days',
			'humility-12-days'
		],
		authors: [
			'corrie-ten-boom',
			'elisabeth-elliot',
			'watchman-nee',
			'amy-carmichael',
			'c-t-studd',
			'hudson-taylor',
			'david-livingstone'
		],
		invite: {
			text: 'Des livres chrétiens gratuits pour les ados sur Ochorus : histoires vraies, classiques racontés pour eux et méditations de trente jours. Sans pub ni inscription.',
			href: '/teens'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{
				q: 'Les adolescents doivent-ils s’inscrire ?',
				a: 'Non. Tout le monde peut lire sans compte. Un compte gratuit reste possible : il garde la progression, les notes et les livres enregistrés à jour sur tous les appareils.'
			},
			{
				q: 'Pour quel âge sont les livres pour ados ?',
				a: 'Les éditions pour ados sont écrites pour les grands enfants et les adolescents. Pour les plus jeunes, les livres pour jeunes lecteurs racontent les mêmes classiques plus simplement.'
			},
			{
				q: 'Peut-on y envoyer des adolescents sans crainte ?',
				a: 'Ochorus n’a ni publicité ni rien à acheter. C’est une bibliothèque de livres chrétiens, et rien d’autre ne vient leur disputer leur attention.'
			}
		],
		closeHeading: 'Donnez à votre groupe quelque chose de bon à lire',
		closeBody: 'Commencez par les livres pour adolescents, ou choisissez un plan de lecture à suivre ensemble.'
	},
	{
		slug: 'campus',
		title: 'Des classiques chrétiens gratuits pour les étudiants',
		lead: 'Pascal, Augustin et Edwards sur la foi et la raison, et les étudiants qui ont changé le monde, de David Brainerd à C. T. Studd. Gratuits sur téléphone : rien à acheter pour un budget d’étudiant.',
		seoTitle: 'Livres chrétiens gratuits pour les étudiants',
		seoDescription:
			'Classiques chrétiens gratuits pour les étudiants et les groupes bibliques universitaires : Pascal, Augustin et Edwards sur la foi et la raison.',
		primary: { href: '#shelves', label: 'Des livres pour les grandes questions' },
		secondary: { href: '/plans', label: 'Voir les plans de lecture' },
		pointsHeading: 'Pourquoi les groupes d’étudiants utilisent Ochorus',
		points: [
			{
				icon: 'search',
				title: 'Une foi qui pense',
				body: 'Les Pensées et Les Provinciales de Pascal, les Confessions d’Augustin et Edwards sur la liberté de la volonté prennent les questions difficiles au sérieux.',
				link: { href: '#shelves', label: 'Voir les livres' }
			},
			{
				icon: 'globe',
				title: 'Des étudiants qui ont changé le monde',
				body: 'David Brainerd a quitté Yale pour la frontière, C. T. Studd a quitté Cambridge pour la Chine. Leurs histoires sont ici.',
				link: { href: '#shelves', label: 'Lire leurs histoires' }
			},
			{
				icon: 'book',
				title: 'Gratuit pour chaque étudiant',
				body: 'Rien à acheter, aucun compte à créer. Partagez un seul lien dans le groupe, et chacun peut lire le soir même.',
				link: { href: '/books', label: 'Parcourir les livres' }
			}
		],
		ideasHeading: 'Des idées pour le campus',
		ideas: [
			{
				title: 'Un club de lecture pour sceptiques',
				body: 'Lisez les Pensées avec des amis qui se demandent si le christianisme est vrai.'
			},
			{
				title: 'Un plan pour le semestre',
				body: 'Commencez un plan au début du semestre et retrouvez-vous chaque semaine pour en parler.'
			},
			{
				title: 'Pour les vacances',
				body: 'Donnez à chaque étudiant un classique à lire pendant l’été.'
			}
		],
		shelves: [
			{
				title: 'Foi et raison',
				note: 'Des livres pour les grandes questions.',
				picks: [
					'pensees',
					'provincial-letters',
					'life-of-pascal',
					'confessions',
					'freedom-of-the-will',
					'religious-affections',
					'on-the-incarnation'
				]
			},
			{
				title: 'Pour la vie intérieure',
				note: 'Des classiques pour l’étudiant qui veut grandir.',
				picks: [
					'a-serious-call',
					'the-imitation-of-christ',
					'mortification-of-sin',
					'the-bruised-reed',
					'humility-2',
					'the-masters-indwelling',
					'union-and-communion'
				]
			},
			{
				title: 'Des étudiants qui ont changé le monde',
				note: 'Des vies commencées sur les bancs et données.',
				picks: [
					'life-and-diary-of-david-brainerd',
					'c-t-studd-a-life-teens',
					'c-s-lewis-a-life-teens',
					'john-hyde-a-life-teens',
					'watchman-nee-a-life',
					'orthodoxy-teens',
					'pensees-teens'
				]
			}
		],
		plans: ['the-puritan-heart', 'voices-of-the-early-church', 'deeper-life-in-christ', 'humility-12-days'],
		authors: [
			'blaise-pascal',
			'augustine-of-hippo',
			'jonathan-edwards',
			'john-owen',
			'david-brainerd',
			'g-k-chesterton',
			'c-s-lewis'
		],
		series: [CHRIST_GRACE_SERIES],
		invite: {
			text: 'Notre groupe d’étudiants lit ensemble les grands classiques chrétiens sur Ochorus : Pascal, Augustin et d’autres, gratuits sur téléphone et sans inscription.',
			href: '/books'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{
				q: 'Peut-on citer ces livres dans un devoir ?',
				a: 'Oui. Les textes classiques appartiennent au domaine public et peuvent être cités librement ; chaque page de livre en nomme l’auteur.'
			},
			{ q: 'Faut-il créer un compte ?', a: ACCOUNT_ANSWER }
		],
		closeHeading: 'Les classiques sur le campus',
		closeBody: 'Commencez un plan de lecture avec votre groupe, ou offrez à un ami un livre pour les grandes questions.'
	},
	{
		slug: 'missionaries',
		title: 'Des classiques chrétiens à partager, gratuits, dans les langues que vous servez',
		lead: 'Une bibliothèque gratuite que vous pouvez offrir à n’importe qui avec un simple lien : rien à payer, aucune inscription. Les grands classiques, des sermons et des vies de missionnaires, avec des éditions complètes en plusieurs langues.',
		seoTitle: 'Livres chrétiens gratuits pour les missionnaires',
		seoDescription:
			'Classiques chrétiens, sermons et vies de missionnaires à partager avec ceux que vous servez, en éditions complètes dans plusieurs langues. Gratuit, sans compte.',
		primary: { href: '#languages', label: 'Voir ce que chaque langue propose' },
		secondary: { href: '/biographies', label: 'Vies de missionnaires' },
		pointsHeading: 'Pourquoi les missionnaires utilisent Ochorus',
		points: [
			{
				icon: 'share',
				title: 'Gratuit, à partager avec tous',
				body: 'Chaque livre et chaque sermon est gratuit, sans compte : on peut envoyer un lien à un nouveau croyant, qui commence à lire aussitôt.',
				link: { href: '/books', label: 'Parcourir les livres' }
			},
			{
				icon: 'globe',
				title: 'Des éditions complètes en plusieurs langues',
				body: `Les livres paraissent en éditions complètes ${IN_LANGUAGES}. D’autres langues suivront, pour que chacun puisse lire dans sa propre langue.`,
				link: { href: '#languages', label: 'Voir ce que chaque langue propose' }
			},
			{
				icon: 'compass',
				title: 'La vie de ceux qui nous ont précédés',
				body: 'Hudson Taylor, David Brainerd, Amy Carmichael, George Müller, Samuel Ajayi Crowther et d’autres, à travers leurs propres écrits et leurs biographies.',
				link: { href: '/biographies', label: 'Lire les biographies' }
			},
			{
				icon: 'calendar',
				title: 'Un chemin pour les nouveaux croyants',
				body: 'Les plans de lecture font parcourir un livre à un nouveau chrétien, une courte lecture par jour, et des livres clairs comme Le chemin vers Dieu sont un bon premier pas.',
				link: { href: '/plans', label: 'Voir les plans de lecture' }
			}
		],
		ideasHeading: 'Des idées pour votre mission',
		ideas: [
			{
				title: 'Le discipulat par un lien',
				body: 'Envoyez à chaque nouveau croyant le même court plan de lecture, et reprenez ce qu’il a lu quand vous vous voyez.'
			},
			{
				title: 'Former des responsables locaux',
				body: 'Lisez Le pasteur réformé de Baxter ou Comment amener les hommes à Christ de Torrey avec ceux que vous formez.'
			},
			{
				title: 'De la force pour durer',
				body: 'Quand l’œuvre est rude, lisez les récits et les lettres de ceux qui ont servi avant vous.'
			},
			{
				title: 'Vos soutiens restés au pays',
				body: 'Orientez vos amis qui prient vers les vies de missionnaires qui ont façonné votre propre appel.'
			}
		],
		shelves: [
			{
				title: 'Des vies qui ont envoyé des ouvriers',
				note: 'Les récits et les vies de ceux qui sont partis avant vous.',
				picks: [
					'things-as-they-are',
					'men-and-women-who-gave-everything-2',
					'tukutendereza',
					'watchman-nee-a-life',
					'a-retrospect-teens',
					'stepping-stones-2',
					'life-experience-gospel-labours'
				]
			},
			{
				title: 'Pour former des responsables locaux',
				note: 'Des livres à lire avec ceux que vous faites grandir.',
				picks: [
					'how-to-bring-men-to-christ',
					'the-reformed-pastor',
					'the-fundamental-doctrines-of-the-christian-faith',
					'men-who-tended-the-flock-2',
					'men-of-prayer-2',
					'the-person-and-work-of-the-holy-spirit',
					'key-teachings-of-richard-baxter',
					'clothed-with-strength-and-dignity'
				]
			},
			{
				title: 'Pour les nouveaux croyants',
				note: 'De premiers livres clairs et chaleureux, à offrir à qui vient de croire.',
				picks: [
					'the-way-to-god',
					'all-of-grace',
					'around-the-wicket-gate',
					'pilgrims-progress',
					'absolute-surrender',
					'the-secret-of-guidance',
					'thoughts-for-the-quiet-hour'
				]
			}
		],
		plans: [
			'deeper-life-in-christ',
			'school-of-prayer-31-days',
			'power-from-on-high',
			'humility-12-days'
		],
		authors: [
			'hudson-taylor',
			'david-brainerd',
			'amy-carmichael',
			'george-muller',
			'samuel-ajayi-crowther',
			'john-r-mott',
			'david-livingstone'
		],
		languages: true,
		invite: {
			text: 'Des classiques chrétiens gratuits à lire sur n’importe quel téléphone, en plusieurs langues, sans rien payer ni s’inscrire : Ochorus.',
			href: '/books'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{
				q: 'Les personnes que je sers ont-elles besoin d’un compte ?',
				a: 'Non. Toute personne qui a le lien peut lire, sans rien payer et sans s’inscrire. Un compte gratuit reste possible et sert seulement à garder la progression et les notes à jour sur plusieurs appareils.'
			},
			{
				q: 'Quelles langues sont disponibles ?',
				a: `Les livres paraissent ${IN_LANGUAGES}. Chaque langue a ses propres éditions : la bibliothèque de chaque langue ne montre que ce qui y a été publié.`
			},
			{
				q: 'Peut-on demander un livre dans une langue que nous servons ?',
				a: 'Écrivez-nous. Nous serions heureux de savoir quels livres et quelles langues aideraient le plus votre œuvre.'
			}
		],
		closeHeading: 'Partagez les classiques avec ceux que vous servez',
		closeBody: 'Parcourez la bibliothèque, ou commencez par la vie des missionnaires qui vous ont précédés.'
	},
	{
		slug: 'african-churches',
		title: 'Des classiques chrétiens gratuits pour les Églises d’Afrique',
		lead: 'Augustin, Athanase et Antoine étaient africains, comme Samuel Ajayi Crowther et les frères et sœurs du réveil d’Afrique de l’Est. Leurs livres, et les grands classiques en français, en anglais, en swahili et en luganda, gratuits sur téléphone.',
		seoTitle: 'Livres chrétiens gratuits pour l’Afrique',
		seoDescription:
			'Classiques chrétiens gratuits pour les Églises d’Afrique : les Pères africains, le réveil d’Afrique de l’Est et Samuel Ajayi Crowther. Sans inscription.',
		primary: { href: '#languages', label: 'Lire dans votre langue' },
		secondary: { href: '#shelves', label: 'L’histoire de l’Afrique' },
		pointsHeading: 'Pourquoi les Églises d’Afrique utilisent Ochorus',
		points: [
			{
				icon: 'globe',
				title: 'Dans les langues de votre peuple',
				body: `Les livres paraissent en éditions complètes ${IN_LANGUAGES}, et d’autres langues suivront.`,
				link: { href: '#languages', label: 'Voir chaque langue' }
			},
			{
				icon: 'flame',
				title: 'Le réveil d’Afrique de l’Est',
				body: 'Tukutendereza raconte le réveil des Balokole, né en Ouganda en 1929 et répandu dans six pays.',
				link: { href: '#shelves', label: 'Voir les livres' }
			},
			{
				icon: 'book',
				title: 'Les Pères de l’Église d’Afrique',
				body: 'Augustin d’Hippone, Athanase d’Alexandrie et Antoine d’Égypte ont façonné la foi de toute l’Église. Leurs livres sont ici en entier.',
				link: { href: '#shelves', label: 'Voir les livres' }
			},
			{
				icon: 'heart',
				title: 'Gratuit, et imprimé aussi',
				body: 'Chaque livre se lit gratuitement, sans compte. Ochorus imprime aussi des livres et les offre lors de conférences pastorales, dans des Églises, des écoles et des prisons d’Afrique de l’Est.',
				link: { href: '/about', label: 'À propos de l’œuvre' }
			}
		],
		ideasHeading: 'Des idées pour votre Église',
		ideas: [
			{
				title: 'Lire dans sa langue',
				body: 'Envoyez chaque membre vers la bibliothèque dans sa propre langue : tout le site s’affiche alors dans cette langue.'
			},
			{
				title: 'Raconter le réveil',
				body: 'Lisez Tukutendereza avec votre communauté et demandez-vous ce que ce réveil vous dit aujourd’hui.'
			},
			{
				title: 'Des héros pour les enfants',
				body: 'Lisez avec les enfants la vie de Samuel Ajayi Crowther, le garçon d’Osogun devenu évêque.'
			}
		],
		shelves: [
			{
				title: 'L’Église en Afrique, hier et aujourd’hui',
				note: 'Des Pères du désert au réveil d’Afrique de l’Est.',
				picks: [
					'tukutendereza',
					'confessions',
					'on-the-incarnation',
					'life-of-antony',
					'amanda-smith-autobiography',
					'samuel-ajayi-crowther-a-life-teens',
					'mary-slessor-a-life-teens'
				]
			},
			{
				title: 'Pour les enfants et les ados',
				note: 'Les mêmes vies, racontées aux jeunes lecteurs.',
				picks: [
					'samuel-ajayi-crowther-a-life-children',
					'mary-slessor-a-life-children',
					'david-livingstone-a-life-children',
					'david-livingstone-a-life-teens',
					'amanda-smith-autobiography-teens',
					'confessions-teens',
					'life-of-antony-teens'
				]
			}
		],
		plans: ['voices-of-the-early-church', 'faith-in-the-fire', 'deeper-life-in-christ', 'first-steps-for-teens'],
		authors: [
			'augustine-of-hippo',
			'athanasius-of-alexandria',
			'samuel-ajayi-crowther',
			'simeon-nsibambi',
			'mary-slessor',
			'amanda-berry-smith',
			'david-livingstone'
		],
		languages: true,
		invite: {
			text: 'Des classiques chrétiens gratuits en français, en anglais, en swahili et en luganda, d’Augustin au réveil d’Afrique de l’Est, sur Ochorus.',
			href: '/books'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{
				q: 'Quelles langues trouve-t-on ?',
				a: `Les livres paraissent en éditions complètes ${IN_LANGUAGES}. Chaque langue a sa propre bibliothèque.`
			},
			{
				q: 'Pouvons-nous recevoir des livres imprimés ?',
				a: 'Ochorus imprime des livres et les offre lors de conférences pastorales, dans des Églises, des écoles et des prisons d’Afrique de l’Est. Si votre Église souhaite y prendre part, écrivez-nous.'
			}
		],
		closeHeading: 'L’histoire de l’Afrique, dans les langues de l’Afrique',
		closeBody: 'Ouvrez la bibliothèque dans votre langue, ou commencez par l’histoire du réveil d’Afrique de l’Est.'
	},
	{
		slug: 'chaplains',
		title: 'Des classiques chrétiens gratuits pour les aumôniers de prison, d’hôpital et des armées',
		lead: 'Des livres et des sermons pour ceux qui traversent l’enfermement, la maladie, le deuil ou le danger, gratuits et sans compte. Bunyan a écrit en prison ; Ignace a écrit ses lettres en marchant vers le martyre ; Hannah Whitall Smith a parlé du Dieu de toute consolation.',
		seoTitle: 'Livres chrétiens gratuits pour les aumôniers',
		seoDescription:
			'Classiques chrétiens et sermons gratuits pour aumôniers de prison, d’hôpital et des armées : souffrance, deuil, espérance, et éditions simplifiées. Sans compte.',
		primary: { href: '#shelves', label: 'Des livres pour les jours difficiles' },
		secondary: { href: '/sermons', label: 'Des sermons courts' },
		pointsHeading: 'Pourquoi les aumôniers utilisent Ochorus',
		points: [
			{
				icon: 'book',
				title: 'Gratuit, sans rien à remplir',
				body: 'Chaque livre et chaque sermon se lit gratuitement sans compte : on peut l’offrir à n’importe qui, sans budget, sans formulaire et sans identifiant.',
				link: { href: '/books', label: 'Parcourir les livres' }
			},
			{
				icon: 'heart',
				title: 'Écrits dans les lieux difficiles',
				body: 'Des classiques écrits en prison, dans la maladie ou sous la persécution : Le Voyage du pèlerin, les lettres d’Ignace, les Pensées de Pascal et la vie de Watchman Nee.',
				link: { href: '/topics', label: 'Parcourir par thème' }
			},
			{
				icon: 'mic',
				title: 'Un sermon pour une visite',
				body: 'Des sermons courts de Spurgeon, Moody, Corrie ten Boom et d’autres se lisent en une seule visite, dans une chambre ou une cellule, et beaucoup sont accompagnés de questions d’étude.',
				link: { href: '/sermons', label: 'Lire les sermons' }
			},
			{
				icon: 'layers',
				title: 'Des mots plus simples quand il le faut',
				body: 'Plusieurs classiques sont racontés en langage simple dans des éditions pour jeunes lecteurs et pour ados, qui conviennent aussi aux adultes pour qui les originaux sont difficiles.',
				link: { href: '/young-readers', label: 'Voir les éditions simplifiées' }
			}
		],
		ideasHeading: 'Des idées pour votre aumônerie',
		ideas: [
			{
				title: 'Un livre pour les longues journées',
				body: 'À quelqu’un qui fait face à un long séjour, donnez le lien vers un seul livre et un plan de lecture à suivre, une courte lecture par jour.'
			},
			{
				title: 'Un groupe d’étude',
				body: 'Lisez ensemble un sermon chaque semaine et parcourez ses questions.'
			},
			{
				title: 'Des mots pour le deuil et la peur',
				body: 'Tournez-vous vers Le Dieu de toute consolation, Toutes choses concourent au bien ou Le Roseau froissé pour ceux qui souffrent.'
			},
			{
				title: 'Une promesse pour chaque jour',
				body: 'Le carnet de chèques de la banque de la foi de Spurgeon offre une promesse de l’Écriture pour chaque jour de l’année.'
			}
		],
		shelves: [
			{
				title: 'Pour la souffrance et le deuil',
				note: 'Du réconfort pour les longues nuits.',
				picks: [
					'the-god-of-all-comfort',
					'all-things-for-good',
					'the-bruised-reed',
					'he-holds-my-tomorrows',
					'cheque-book',
					'the-unselfishness-of-god',
					'days-of-heaven-upon-earth'
				]
			},
			{
				title: 'Depuis les lieux difficiles',
				note: 'Des livres écrits en prison, dans la maladie ou sous la persécution, et des vies éprouvées.',
				picks: [
					'pilgrims-progress',
					'epistles-of-ignatius',
					'pensees',
					'watchman-nee-a-life',
					'men-and-women-who-gave-everything-2',
					'a-brand-plucked-from-the-fire',
					'life-experience-gospel-labours'
				]
			},
			{
				title: 'Avec des mots plus simples',
				note: 'Des récits qui conviennent à tout adulte pour qui les originaux sont difficiles.',
				picks: [
					'pilgrims-progress-teens',
					'all-of-grace-teens',
					'the-life-of-trust-teens',
					'a-retrospect-teens',
					'talks-to-the-farmer-teens',
					'amanda-smith-autobiography-teens',
					'corrie-ten-boom-a-life-children',
					'the-practice-of-the-presence-of-god-children'
				]
			}
		],
		plans: [
			'faith-in-the-fire',
			'the-puritan-heart',
			'humility-12-days',
			'the-inner-chamber-month'
		],
		authors: [
			'john-bunyan',
			'corrie-ten-boom',
			'hannah-whitall-smith',
			'richard-sibbes',
			'thomas-watson',
			'ignatius-of-antioch',
			'dietrich-bonhoeffer'
		],
		invite: {
			text: 'Des livres chrétiens et des sermons courts pour les jours difficiles, gratuits sur Ochorus. Aucun compte : il suffit d’ouvrir le lien et de lire.',
			href: '/books'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{
				q: 'Le lecteur a-t-il besoin d’un compte ?',
				a: 'Non. Tout le monde peut lire sans s’inscrire, sans rien à remplir. Un compte gratuit reste possible et sert seulement à garder la progression et les notes à jour sur plusieurs appareils.'
			},
			{
				q: 'Y a-t-il quelque chose pour ceux qui ont du mal à lire ?',
				a: 'Oui. Les éditions pour jeunes lecteurs et pour ados racontent plusieurs classiques avec des mots plus simples, et chaque chapitre peut s’afficher en plus grands caractères, avec plus d’espace entre les lignes.'
			}
		],
		closeHeading: 'Apportez les classiques à ceux que vous servez',
		closeBody: 'Parcourez la bibliothèque, ou commencez par un sermon court à lire en une seule visite.'
	},
	{
		slug: 'prison-ministry',
		title: 'Des livres d’espérance pour l’aumônerie de prison',
		lead: 'Bunyan a écrit Le Voyage du pèlerin dans une cellule. Ignace a écrit ses lettres en route vers le martyre, et Watchman Nee est mort en prison. Leurs livres, gratuits, pour les visiteurs, les aumôniers et les familles qui portent l’espérance à l’intérieur.',
		seoTitle: 'Livres chrétiens gratuits pour la prison',
		seoDescription:
			'Classiques chrétiens gratuits pour l’aumônerie de prison : des livres écrits dans l’épreuve, des éditions en langage simple et six semaines d’étude.',
		primary: { href: '#series', label: 'Six semaines d’étude' },
		secondary: { href: '/books', label: 'Explorer la bibliothèque' },
		pointsHeading: 'Pourquoi l’aumônerie de prison utilise Ochorus',
		points: [
			{
				icon: 'heart',
				title: 'Écrits par ceux qui ont connu la prison',
				body: 'Bunyan, Ignace et Watchman Nee ont écrit ou souffert derrière les barreaux. Leurs mots ont du poids pour ceux qui y sont aujourd’hui.',
				link: { href: '#shelves', label: 'Voir les livres' }
			},
			{
				icon: 'mic',
				title: 'Une étude pour chaque visite',
				body: 'Six sermons sur le pardon, un nouveau départ et le brigand sur la croix, chacun avec des questions d’étude et leurs réponses, assez courts pour une seule visite.',
				link: { href: '#series', label: 'Voir les six semaines' }
			},
			{
				icon: 'layers',
				title: 'Des mots simples pour chaque lecteur',
				body: 'Beaucoup de classiques sont racontés en langage simple dans les éditions pour ados, qui conviennent aux adultes que l’original rebute.',
				link: { href: '/young-readers', label: 'Voir les éditions simples' }
			},
			{
				icon: 'book',
				title: 'Gratuit, sans inscription',
				body: 'Chaque livre et chaque sermon se lit gratuitement, sans compte. Si vous souhaitez imprimer des livres pour une prison, écrivez-nous d’abord.',
				link: { href: '/contact', label: 'Nous écrire' }
			}
		],
		ideasHeading: 'Des idées pour votre aumônerie',
		ideas: [
			{
				title: 'Une étude biblique chaque semaine',
				body: 'Lisez ensemble l’un des six sermons chaque semaine et parlez de ses questions.'
			},
			{
				title: 'Pour les familles à l’extérieur',
				body: 'Envoyez le même livre à un proche, pour qu’il le lise en même temps que celui qu’il visite.'
			},
			{
				title: 'Après la sortie',
				body: 'Donnez le lien d’un plan de lecture pour les premières semaines dehors. Cela ne coûte rien et fonctionne sur tout téléphone.'
			}
		],
		shelves: [
			{
				title: 'Écrits dans l’épreuve',
				note: 'Des livres écrits en prison, ou par ceux qui ont souffert pour leur foi.',
				picks: [
					'pilgrims-progress',
					'grace-abounding',
					'epistles-of-ignatius',
					'watchman-nee-a-life',
					'foxes-book-of-martyrs-teens',
					'men-and-women-who-gave-everything-2',
					'the-bruised-reed'
				]
			},
			{
				title: 'Un nouveau départ',
				note: 'La grâce pour le premier des pécheurs, et un chemin pour recommencer.',
				picks: [
					'the-way-to-god',
					'all-of-grace',
					'around-the-wicket-gate',
					'a-call-to-the-unconverted',
					'cheque-book',
					'how-to-succeed-in-the-christian-life',
					'the-god-of-all-comfort'
				]
			},
			{
				title: 'En termes simples',
				note: 'Des récits pour ceux que l’original rebute.',
				picks: [
					'pilgrims-progress-teens',
					'all-of-grace-teens',
					'the-way-to-god-teens',
					'grace-abounding-teens',
					'corrie-ten-boom-a-life-teens',
					'the-bruised-reed-teens',
					'watchman-nee-a-life-teens'
				]
			}
		],
		plans: ['faith-in-the-fire', 'first-steps-for-teens', 'deeper-life-in-christ', 'humility-12-days'],
		authors: [
			'john-bunyan',
			'corrie-ten-boom',
			'watchman-nee',
			'ignatius-of-antioch',
			'charles-h-spurgeon',
			'dwight-l-moody',
			'richard-sibbes'
		],
		series: [
			{
				title: 'Six semaines d’espérance',
				note: 'Le pardon, un nouveau départ et le brigand sur la croix : un sermon par semaine, assez court pour une seule visite.',
				picks: [
					'the-dying-thief',
					'how-to-forgive',
					'rest',
					'every-mans-need-of-a-refuge',
					'the-new-birth',
					'behold-the-lamb-of-god',
					'the-ravens-cry',
					'all-sufficiency'
				]
			}
		],
		invite: {
			text: 'Des livres chrétiens d’espérance, dont beaucoup ont été écrits dans l’épreuve, gratuits sur Ochorus. Sans inscription.',
			href: '/books'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{
				q: 'Pouvons-nous imprimer des livres pour une prison ?',
				a: 'Écrivez-nous d’abord : nous serons heureux d’en parler. Ochorus imprime déjà des livres et les offre dans des prisons d’Afrique de l’Est.'
			},
			{
				q: 'Et pour les lecteurs que la langue ancienne rebute ?',
				a: 'Beaucoup de classiques existent en éditions pour ados, en langage simple. En ligne, chaque chapitre peut aussi s’afficher en plus grands caractères, avec plus d’espace entre les lignes.'
			}
		],
		closeHeading: 'Portez l’espérance à l’intérieur',
		closeBody: 'Commencez les six semaines d’étude lors de votre prochaine visite, ou parcourez la bibliothèque.'
	},
	{
		slug: 'bible-colleges',
		title: 'Une bibliothèque gratuite de sources pour les instituts bibliques et facultés de théologie',
		lead: 'Les Pères de l’Église, Pascal, les puritains et les prédicateurs des réveils, gratuits pour chaque étudiant et chaque enseignant. Une bibliothèque théologique toute prête pour n’importe quel institut, quel que soit son budget.',
		seoTitle: 'Sources chrétiennes gratuites pour les instituts bibliques',
		seoDescription:
			'Sources gratuites pour instituts bibliques et facultés de théologie : Pères de l’Église, Pascal, puritains et prédicateurs des réveils, avec biographies.',
		primary: { href: '#shelves', label: 'Voir les listes de lecture' },
		secondary: { href: '/originals', label: 'Compagnons d’étude' },
		pointsHeading: 'Pourquoi les instituts bibliques utilisent Ochorus',
		points: [
			{
				icon: 'book',
				title: 'Les sources, sans frais',
				body: 'Clément de Rome, Ignace d’Antioche, Athanase, saint Augustin, Thomas a Kempis, Owen, Baxter et Sibbes : les textes eux-mêmes, gratuits pour chaque étudiant.',
				link: { href: '/biographies', label: 'Rencontrer les auteurs' }
			},
			{
				icon: 'page',
				title: 'Pascal dans le texte',
				body: 'Les Pensées et Les Provinciales se lisent dans le français de Pascal, avec la Vie de Blaise Pascal par sa sœur pour les replacer dans leur temps.',
				link: { href: '/books', label: 'Parcourir les livres' }
			},
			{
				icon: 'list',
				title: 'Des compagnons d’étude',
				body: 'La collection Les enseignements clés présente la vie et la pensée d’un auteur, de Richard Baxter à Andrew Murray.',
				link: { href: '/originals', label: 'Voir les compagnons' }
			},
			{
				icon: 'mic',
				title: 'Des sermons à étudier',
				body: 'Des sermons de Luther, Chrysostome, Edwards, Whitefield, Wesley et Spurgeon, chacun accompagné de questions d’étude : une ressource pour les cours d’homilétique.',
				link: { href: '/sermons', label: 'Lire les sermons' }
			}
		],
		ideasHeading: 'Des idées pour votre institut',
		ideas: [
			{
				title: 'Lectures d’histoire de l’Église',
				body: 'Faites lire Sur l’incarnation du Verbe, Les Confessions et Les épîtres d’Ignace en parallèle du cours, chaque étudiant lisant le même texte.'
			},
			{
				title: 'Théologie pastorale',
				body: 'Lisez Le pasteur réformé de Baxter et Des hommes qui ont pris soin du troupeau avec ceux qui se préparent au ministère.'
			},
			{
				title: 'Cours de prédication',
				body: 'Étudiez les sermons d’Edwards, Whitefield, Wesley et Spurgeon, et voyez comment chacun a traité son texte.'
			},
			{
				title: 'Formation spirituelle',
				body: 'Accompagnez les lectures académiques de classiques de dévotion comme L’Imitation de Jésus-Christ et À l’école de la prière avec Christ.'
			}
		],
		shelves: [
			{
				title: 'Des Pères de l’Église à Pascal',
				note: 'L’Église ancienne, le Moyen Âge et le Grand Siècle, dans leurs propres mots.',
				picks: [
					'first-epistle-of-clement',
					'epistles-of-ignatius',
					'on-the-incarnation',
					'life-of-antony',
					'confessions',
					'the-imitation-of-christ',
					'pensees',
					'provincial-letters'
				]
			},
			{
				title: 'Des puritains aux réveils',
				note: 'La théologie puritaine et l’enseignement des prédicateurs des réveils.',
				picks: [
					'mortification-of-sin',
					'the-reformed-pastor',
					'the-bruised-reed',
					'all-things-for-good',
					'the-fundamental-doctrines-of-the-christian-faith',
					'the-person-and-work-of-the-holy-spirit',
					'the-fourfold-gospel',
					'key-teachings-of-richard-baxter'
				]
			},
			{
				title: 'Théologie pastorale et spirituelle',
				note: 'Pour la formation au ministère et la vie intérieure du serviteur.',
				picks: [
					'school-of-prayer',
					'power-through-prayer',
					'men-who-tended-the-flock-2',
					'humility-2',
					'godliness',
					'the-inner-chamber',
					'holy-in-christ'
				]
			}
		],
		plans: [
			'voices-of-the-early-church',
			'the-puritan-heart',
			'praying-men',
			'school-of-prayer-31-days'
		],
		authors: [
			'augustine-of-hippo',
			'athanasius-of-alexandria',
			'clement-of-rome',
			'ignatius-of-antioch',
			'john-owen',
			'richard-baxter',
			'richard-sibbes',
			'thomas-a-kempis'
		],
		invite: {
			text: 'Les sources de ce cours sont gratuites sur Ochorus : les Pères de l’Église, Pascal et les puritains, sur n’importe quel appareil, sans compte.',
			href: '/books'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{
				q: 'Les étudiants ont-ils besoin d’un compte ?',
				a: 'Non. Les étudiants peuvent lire sans s’inscrire. Un compte gratuit reste possible : il garde la progression, les notes et les livres enregistrés à jour sur tous les appareils.'
			},
			{
				q: 'Quelles traditions sont représentées ?',
				a: 'La bibliothèque française va de l’Église ancienne au Moyen Âge, de Pascal aux puritains, et jusqu’aux mouvements de réveil et de mission, avec des auteurs de nombreuses traditions. Elle grandit au fil des mois.'
			}
		],
		closeHeading: 'Donnez à vos étudiants toute la tradition',
		closeBody: 'Parcourez la bibliothèque, ou commencez par les biographies des auteurs que vous enseignez.'
	},
	{
		slug: 'schools',
		title: 'Des classiques chrétiens gratuits pour votre classe',
		lead: 'Des sources de vingt siècles d’Église, gratuites pour chaque élève sur n’importe quel appareil. Athanase, saint Augustin, Bunyan et Pascal, des vies de foi, et plusieurs classiques racontés pour les enfants et les adolescents.',
		seoTitle: 'Classiques chrétiens gratuits pour les écoles',
		seoDescription:
			'Classiques chrétiens gratuits pour les écoles : sources pour l’histoire, la littérature et la Bible, biographies, et éditions pour enfants et adolescents.',
		primary: { href: '#shelves', label: 'Listes de lecture par matière' },
		secondary: { href: '/teens', label: 'Livres pour adolescents' },
		pointsHeading: 'Pourquoi les écoles utilisent Ochorus',
		points: [
			{
				icon: 'book',
				title: 'Des lectures imposées sans frais',
				body: 'Chaque livre se lit gratuitement : toute une classe peut lire le même texte sans budget de manuels et sans licences à gérer.',
				link: { href: '/books', label: 'Parcourir les livres' }
			},
			{
				icon: 'layers',
				title: 'Un texte, plusieurs niveaux',
				body: 'Le Voyage du pèlerin et les Entretiens avec le fermier existent en édition pour enfants, en édition pour ados et en texte intégral : une classe hétérogène peut lire la même histoire à différents niveaux.',
				link: { href: '/young-readers', label: 'Voir les éditions pour jeunes lecteurs' }
			},
			{
				icon: 'users',
				title: 'Des biographies pour chaque époque',
				body: 'De longues vies des auteurs, de l’Église ancienne au vingtième siècle, donnent aux élèves l’histoire qui se cache derrière chaque livre.',
				link: { href: '/biographies', label: 'Lire les biographies' }
			},
			{
				icon: 'page',
				title: 'Pascal en version originale',
				body: 'Les Pensées et Les Provinciales se lisent dans le français de Pascal, de quoi relier le cours de lettres et l’histoire des idées.',
				link: { href: '/books', label: 'Parcourir les livres' }
			}
		],
		ideasHeading: 'Des idées pour votre école',
		ideas: [
			{
				title: 'L’histoire de l’Église par les sources',
				body: 'Lisez Sur l’incarnation du Verbe d’Athanase, Les Confessions de saint Augustin et la Première épître de Clément en parallèle de l’histoire qu’ils ont vécue.'
			},
			{
				title: 'Une littérature d’héritage chrétien',
				body: 'Étudiez Le Voyage du pèlerin et les Pensées de Pascal, avec des éditions pour les plus jeunes quand elles existent.'
			},
			{
				title: 'Des exposés biographiques',
				body: 'Laissez chaque élève choisir un auteur, lire sa biographie, et présenter ce qu’il croyait et pourquoi cela comptait.'
			},
			{
				title: 'Chapelle et temps de recueillement',
				body: 'Utilisez un plan de lecture ou un sermon court pour une chapelle ou un moment de recueillement en classe.'
			}
		],
		shelves: [
			{
				title: 'Des sources pour l’histoire',
				note: 'Vingt siècles d’Église, lus dans les mots de ceux qui les ont vécus.',
				picks: [
					'on-the-incarnation',
					'confessions',
					'first-epistle-of-clement',
					'life-of-antony',
					'epistles-of-ignatius',
					'life-experience-gospel-labours',
					'tukutendereza',
					'life-of-pascal'
				]
			},
			{
				title: 'Une littérature d’héritage chrétien',
				note: 'Allégorie, pensées, polémique et récits pour le cours de lettres.',
				picks: [
					'pilgrims-progress',
					'pensees',
					'provincial-letters',
					'the-imitation-of-christ',
					'talks-to-the-farmer',
					'things-as-they-are',
					'around-the-wicket-gate'
				]
			},
			{
				title: 'Pour les plus jeunes',
				note: 'Des éditions pour ados et pour enfants pour les petites classes.',
				picks: [
					'pilgrims-progress-teens',
					'talks-to-the-farmer-teens',
					'a-retrospect-teens',
					'amanda-smith-autobiography-teens',
					'pilgrims-progress-children',
					'mary-slessor-a-life-children',
					'c-s-lewis-a-life-children',
					'brave-for-god'
				]
			}
		],
		plans: [
			'voices-of-the-early-church',
			'growing-in-wisdom-18-days',
			'first-steps-for-teens',
			'humility-12-days'
		],
		authors: [
			'augustine-of-hippo',
			'athanasius-of-alexandria',
			'john-bunyan',
			'clement-of-rome',
			'thomas-a-kempis',
			'richard-allen',
			'samuel-ajayi-crowther'
		],
		levels: ['pilgrims-progress', 'talks-to-the-farmer'],
		invite: {
			text: 'Nos textes de classe sont gratuits sur Ochorus, sur n’importe quel appareil et à plusieurs niveaux de lecture, sans compte.',
			href: '/books'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{
				q: 'Les élèves ont-ils besoin d’un compte ?',
				a: 'Non. Les élèves peuvent lire sans s’inscrire. Un compte gratuit reste possible : il garde la progression, les notes et les livres enregistrés d’un lecteur à jour sur tous ses appareils.'
			},
			{
				q: 'Pour quels âges est-ce adapté ?',
				a: 'Les éditions pour enfants conviennent aux plus jeunes et à la lecture à voix haute, les éditions pour ados aux grands enfants et aux adolescents, et les textes intégraux aux grands élèves.'
			}
		],
		closeHeading: 'Faites entrer les classiques dans votre classe',
		closeBody: 'Parcourez la bibliothèque, ou commencez par les livres écrits pour les adolescents.'
	},
	{
		slug: 'homeschool',
		title: 'Une bibliothèque gratuite de classiques chrétiens pour l’instruction en famille',
		lead: 'Des livres vivants tirés de vingt siècles d’Église, gratuits sur n’importe quel appareil. Bunyan, saint Augustin, Müller, Hudson Taylor et Spurgeon, avec plusieurs classiques racontés pour les enfants et pour les adolescents.',
		seoTitle: 'Classiques chrétiens gratuits pour l’instruction en famille',
		seoDescription:
			'Livres chrétiens vivants et gratuits pour l’instruction en famille : classiques, vies de missionnaires, éditions pour enfants et ados, plans de lecture.',
		primary: { href: '/young-readers', label: 'Livres pour jeunes lecteurs' },
		secondary: { href: '#plans', label: 'Dévotions en famille' },
		pointsHeading: 'Pourquoi les familles qui instruisent à la maison utilisent Ochorus',
		points: [
			{
				icon: 'book',
				title: 'Une étagère de livres vivants, gratuite',
				body: 'Des classiques chrétiens pour l’histoire, la littérature, la biographie et la Bible. Ni frais de programme ni abonnement, pour une famille comme pour toute une coopérative.',
				link: { href: '/books', label: 'Parcourir les livres' }
			},
			{
				icon: 'layers',
				title: 'La même histoire à chaque niveau',
				body: 'Le Voyage du pèlerin et les Entretiens avec le fermier existent en édition pour enfants, en édition pour ados et en texte intégral : frères et sœurs lisent la même histoire, chacun à son niveau.',
				link: { href: '/young-readers', label: 'Voir les éditions pour jeunes lecteurs' }
			},
			{
				icon: 'calendar',
				title: 'Un programme tout prêt',
				body: 'Les plans de lecture proposent une courte lecture par jour, dont des dévotions familiales de cinq minutes.',
				link: { href: '/plans', label: 'Voir les plans de lecture' }
			},
			{
				icon: 'page',
				title: 'Facile à lire pour les jeunes yeux',
				body: 'Chaque chapitre peut s’afficher en plus grands caractères, avec plus d’espace entre les lignes : pour un jeune lecteur qui suit les mots, ou pour la lecture partagée à voix haute.'
			}
		],
		ideasHeading: 'Des idées pour l’instruction en famille',
		ideas: [
			{
				title: 'L’histoire de l’Église par les sources',
				body: 'Lisez Les Confessions de saint Augustin, Sur l’incarnation du Verbe d’Athanase et la Vie d’Antoine en parallèle des leçons d’histoire, avec les biographies des auteurs pour le contexte.'
			},
			{
				title: 'Des vies de missionnaires',
				body: 'Les histoires vraies de George Müller, Hudson Taylor, Mary Slessor et Amanda Smith, racontées pour les enfants et les adolescents.'
			},
			{
				title: 'Des clubs de lecture en coopérative',
				body: 'Chaque famille peut lire le même livre sans frais. Partagez un lien et retrouvez-vous pour en parler.'
			},
			{
				title: 'Le temps du matin',
				body: 'Ouvrez la journée avec un plan de dévotions familiales ou une page des Pensées pour l’heure du recueillement de Moody.'
			}
		],
		shelves: [
			{
				title: 'À lire à voix haute aux petits',
				note: 'Des histoires à partager autour de la table ou au coucher.',
				picks: [
					'pilgrims-progress-children',
					'the-life-of-trust-children',
					'brave-for-god',
					'brave-for-god-2',
					'mary-slessor-a-life-children',
					'the-practice-of-the-presence-of-god-children',
					'talks-to-the-farmer-children',
					'amanda-smith-autobiography-children'
				]
			},
			{
				title: 'Collège et lycée',
				note: 'Les éditions pour ados, et des livres que les plus grands sont prêts à lire.',
				picks: [
					'pilgrims-progress-teens',
					'a-retrospect-teens',
					'the-life-of-trust-teens',
					'talks-to-the-farmer-teens',
					'amanda-smith-autobiography-teens',
					'growing-in-wisdom',
					'all-of-grace-teens'
				]
			},
			{
				title: 'Des livres vivants pour l’histoire',
				note: 'L’histoire de l’Église racontée par ceux qui l’ont faite.',
				picks: [
					'on-the-incarnation',
					'confessions',
					'life-of-antony',
					'epistles-of-ignatius',
					'first-epistle-of-clement',
					'life-of-pascal',
					'tukutendereza'
				]
			}
		],
		plans: [
			'family-devotions-pilgrims-journey',
			'family-devotions-heroes-who-trusted-god',
			'family-devotions-brave-and-faithful',
			'family-devotions-talking-with-god',
			'rooted-three-months-books-1-3'
		],
		authors: [
			'george-muller',
			'hudson-taylor',
			'samuel-ajayi-crowther',
			'john-bunyan',
			'amanda-berry-smith',
			'augustine-of-hippo',
			'charles-h-spurgeon'
		],
		levels: ['pilgrims-progress', 'talks-to-the-farmer'],
		invite: {
			text: 'Une bibliothèque gratuite de livres chrétiens vivants pour tous les âges, avec des éditions pour enfants et pour ados et des dévotions familiales : Ochorus.',
			href: '/young-readers'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{
				q: 'Pour quels âges est Ochorus ?',
				a: 'Pour tous. Les éditions pour enfants sont écrites pour les plus jeunes et pour la lecture à voix haute en famille, les éditions pour ados pour les plus grands, et les textes intégraux pour les grands élèves et les parents.'
			},
			{
				q: 'Les éditions pour enfants sont-elles fidèles aux originaux ?',
				a: 'Chaque édition pour jeunes lecteurs raconte le classique avec des mots plus simples, en gardant son histoire et son message. La page de chaque édition renvoie aux autres : un lecteur peut passer à l’édition pour ados puis au texte intégral quand il est prêt.'
			},
			{
				q: 'Notre coopérative ou association peut-elle partager Ochorus avec des familles ?',
				a: 'Avec plaisir. Faites un lien vers cette page ou vers n’importe quel livre, plan ou auteur. Si vous souhaitez parler de l’utilisation d’Ochorus avec un groupe plus large, écrivez-nous.'
			}
		],
		closeHeading: 'Commencez les lectures de ce trimestre',
		closeBody:
			'Parcourez les éditions pour jeunes lecteurs, ou choisissez un plan de lecture à suivre ensemble.'
	},
	{
		slug: 'parents',
		title: 'De grands livres chrétiens pour vos enfants, gratuits',
		lead: 'Des histoires vraies de foi et de courage, des récits classiques et de courtes dévotions familiales, écrits pour les enfants et les adolescents. Gratuits sur n’importe quel appareil, sans publicité et sans compte.',
		seoTitle: 'Livres chrétiens gratuits pour vos enfants',
		seoDescription:
			'Livres chrétiens gratuits pour enfants et ados : histoires vraies de foi, classiques racontés et dévotions familiales de cinq minutes. Sans pub ni compte.',
		primary: { href: '/young-readers', label: 'Livres pour enfants' },
		secondary: { href: '#plans', label: 'Dévotions familiales de cinq minutes' },
		pointsHeading: 'Pourquoi les parents utilisent Ochorus',
		points: [
			{
				icon: 'heart',
				title: 'Des héros dignes d’admiration',
				body: 'De vrais hommes et de vraies femmes qui ont fait confiance à Dieu, parmi eux George Müller, Hudson Taylor, Mary Slessor, Amanda Smith et Corrie ten Boom, avec leur histoire racontée pour les enfants.',
				link: { href: '/young-readers', label: 'Les rencontrer' }
			},
			{
				icon: 'calendar',
				title: 'Des dévotions familiales de cinq minutes',
				body: 'De courts plans de lecture faits pour les familles : un chapitre par soir, lu à voix haute ensemble au coucher ou au petit-déjeuner.',
				link: { href: '/plans', label: 'Voir les plans de lecture' }
			},
			{
				icon: 'layers',
				title: 'Des livres qui grandissent avec eux',
				body: 'Le Voyage du pèlerin existe en édition pour enfants, en édition pour ados et en texte intégral. L’enfant qui l’aime à sept ans pourra lire le livre entier à dix-sept.',
				link: { href: '/teens', label: 'Livres pour adolescents' }
			},
			{
				icon: 'users',
				title: 'Lire ensemble',
				body: 'Chaque chapitre peut s’afficher en plus grands caractères, pour que les enfants suivent les mots pendant que vous le lisez à voix haute.'
			}
		],
		ideasHeading: 'Des idées pour les familles',
		ideas: [
			{
				title: 'Des histoires pour le coucher',
				body: 'Lisez ensemble un chapitre d’une édition pour enfants, et laissez-les suivre les mots au fil de la lecture.'
			},
			{
				title: 'Une habitude quotidienne pour les plus grands',
				body: 'Des méditations de trente jours comme Enracinés et Filles du Roi sont écrites pour qu’un jeune les lise seul sur son téléphone, quelques minutes par jour.'
			},
			{
				title: 'En parler ensemble',
				body: 'Les chapitres sont courts : il reste du temps pour parler de ce que vous avez lu et prier ensemble ensuite.'
			},
			{
				title: 'Quelque chose de sûr à leur confier',
				body: 'Pas de publicité, pas de fil d’actualité, rien à acheter. Seulement de bons livres, prêts dès qu’ils ont envie de lire.'
			}
		],
		shelves: [
			{
				title: 'Histoires du soir',
				note: 'Des favoris à lire ensemble.',
				picks: [
					'pilgrims-progress-children',
					'brave-for-god',
					'the-life-of-trust-children',
					'amanda-smith-autobiography-children',
					'corrie-ten-boom-a-life-children',
					'the-practice-of-the-presence-of-god-children',
					'talks-to-the-farmer-children'
				]
			},
			{
				title: 'Pour les plus grands, à lire seuls',
				note: 'Des méditations de trente jours et des classiques racontés, pour leur propre téléphone.',
				picks: [
					'rooted-1',
					'daughters-of-the-king-2',
					'pilgrims-progress-teens',
					'all-of-grace-teens',
					'the-life-of-trust-teens',
					'growing-in-wisdom',
					'rooted-2'
				]
			},
			{
				title: 'D’autres héros pour les jeunes lecteurs',
				note: 'Des histoires vraies de courage, racontées pour les enfants.',
				picks: [
					'brave-for-god-2',
					'a-retrospect-children',
					'elisabeth-elliot-a-life-children',
					'mary-slessor-a-life-children',
					'pandita-ramabai-a-life-children',
					'john-hyde-a-life-children',
					'c-s-lewis-a-life-children'
				]
			}
		],
		plans: [
			'family-devotions-talking-with-god',
			'family-devotions-heroes-who-trusted-god',
			'family-devotions-brave-and-faithful',
			'family-devotions-pilgrims-journey',
			'rooted-three-months-books-1-3'
		],
		authors: [
			'amanda-berry-smith',
			'george-muller',
			'susanna-wesley',
			'isaac-watts',
			'corrie-ten-boom',
			'hudson-taylor',
			'elisabeth-elliot'
		],
		levels: ['pilgrims-progress', 'talks-to-the-farmer'],
		invite: {
			text: 'Des livres chrétiens gratuits pour enfants et ados sur Ochorus : histoires vraies, récits classiques et dévotions familiales de cinq minutes. Sans pub, rien à acheter.',
			href: '/young-readers'
		},
		questions: [
			{ q: 'Ochorus est-il vraiment gratuit ?', a: FREE_ANSWER },
			{
				q: 'Mon enfant a-t-il besoin d’un compte ?',
				a: 'Non. Tout le monde peut lire sans s’inscrire. Un compte gratuit reste possible : il garde la progression, les notes et les livres enregistrés à jour sur tous les appareils.'
			},
			{
				q: 'Pour quels âges sont les livres ?',
				a: 'Les livres pour jeunes lecteurs se lisent avec un adulte ou seul, les livres pour ados s’adressent aux grands enfants et aux adolescents, et les classiques intégraux les attendent quand ils voudront aller plus loin.'
			},
			{
				q: 'Est-ce sûr pour les enfants ?',
				a: 'Ochorus n’a ni publicité ni rien à acheter. C’est une bibliothèque de livres chrétiens, et rien d’autre ne vient disputer l’attention de votre enfant.'
			}
		],
		closeHeading: 'Trouvez un livre à lire ensemble ce soir',
		closeBody: 'Commencez par les livres pour enfants, ou par les livres pour adolescents.'
	}
];
