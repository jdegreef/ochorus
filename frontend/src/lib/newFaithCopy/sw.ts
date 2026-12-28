import type { NewFaithCopy } from './types';

const copy: NewFaithCopy = {
	seoTitle: 'Mpya katika Imani: wiki zako za kwanza kama Mkristo',
	seoDescription:
		'Umempokea Yesu hivi karibuni? Anza hapa: somo fupi moja kila siku, kitabu cha kwanza kilicho wazi, na majibu rahisi kwa maswali ya kila mwamini mpya. Bure, bila akaunti.',
	eyebrow: 'Mpya katika Imani',
	title: 'Karibu. Umeanza tu.',
	letter: [
		'Kama umemwamini Yesu hivi karibuni, ukurasa huu ni kwa ajili yako.',
		'Huhitaji kujua mengi bado. Mwanzoni hakuna anayejua mengi. Maisha ya Kikristo hujifunzwa siku moja baada ya nyingine, na watu walio katika rafu hizi walijifunza vivyo hivyo kama utakavyojifunza wewe.',
		'Kwa hiyo anza kidogo. Soma somo fupi moja usiku huu, omba kwa maneno yako mwenyewe, kisha urudi kesho. Tutapitia wiki chache zijazo hatua moja baada ya nyingine.'
	],
	free: 'Kila kitu hapa ni bure, kwenye simu yoyote. Huhitaji akaunti.',
	signoff: {
		text: 'Nina hakika na jambo hili: aliyeanza kazi njema ndani yenu ataendelea nayo mpaka aikamilishe siku ya Kristo Yesu.',
		ref: 'Wafilipi 1:6',
		version: 'OWB'
	},
	chapters: {
		label: 'Katika ukurasa huu',
		tonight: 'Usiku huu',
		week: 'Wiki hii',
		month: 'Mwezi huu',
		life: 'Kwa maisha yote'
	},
	tonight: {
		eyebrow: 'Usiku huu',
		minutes: 'Takriban dakika %m%',
		day: 'Siku ya 1: %t%',
		items: ['Soma Siku ya 1 ya mpango', 'Omba kwa maneno yako mwenyewe', 'Rudi kesho kwa Siku ya 2']
	},
	welcomeBack: {
		title: 'Karibu tena. Siku ya %n% iko tayari.',
		body: 'Endelea ulipoishia. Somo moja fupi linatosha kwa leo.',
		button: 'Endelea na Siku ya %n%',
		bar: 'Siku ya %n% · Endelea',
		doneTitle: 'Umemaliza mpango. Hongera.',
		doneButton: 'Chagua cha kusoma baadaye'
	},
	truths: {
		heading: 'Mambo matatu yaliyo kweli kwako sasa',
		note: 'Hata ujisikie vipi usiku huu, Mungu anasema hivi juu yako.',
		items: [
			['Umesamehewa.', '1 Yohana 1:9'],
			['Wewe ni mtoto wa Mungu.', 'Yohana 1:12'],
			['Una amani na Mungu.', 'Warumi 5:1']
		]
	},
	feelings: {
		heading: 'Unavyojisikia ni kawaida',
		body: 'Huenda unajisikia furaha, au faraja, au karibu hakuna kitu. Yote haya ni ya kawaida. Imani yako inasimama juu ya kile Mungu amefanya, si juu ya unavyojisikia usiku huu.'
	},
	notYet: {
		heading: 'Usihangaike na haya bado',
		items: [
			'Kuelewa kila sehemu ya Biblia',
			'Kujua njia “sahihi” ya kuomba',
			'Kurekebisha maisha yako yote wiki hii',
			'Kuwa na jibu kwa kila anayeuliza'
		]
	},
	questionTabs: {
		label: 'Maswali',
		order: 'Kwa mpangilio',
		struggling: 'Inapokuwa ngumu',
		quick: 'Majibu mafupi'
	},
	wordsAll: 'Tazama maneno yote kumi',
	closeSteps: {
		tonight: ['Usiku huu', 'Soma Siku ya 1, na uombe kwa maneno yako mwenyewe.'],
		tomorrow: ['Kesho', 'Rudi kwa Siku ya 2. Somo moja fupi linatosha.'],
		sunday: ['Jumapili', 'Nenda kanisani. Muulize aliyekutumia ukurasa huu anakoabudu.']
	},
	hardDay: {
		button: 'Una siku ngumu?',
		heading: 'Kuna nini?',
		chips: {
			again: 'Nimekosea tena',
			doubt: 'Nina mashaka',
			nothing: 'Sijisikii chochote',
			far: 'Mungu anaonekana yuko mbali'
		},
		readNext: 'Soma kisha',
		close: 'Funga'
	},
	newLife: {
		ask: 'Uliamini lini?',
		askNote: 'Ukiijua siku, iongeze, nasi tutahesabu siku pamoja nawe. Inabaki kwenye kifaa hiki.',
		dateLabel: 'Siku uliyoamini',
		set: 'Hifadhi siku',
		change: 'Badilisha tarehe',
		clear: 'Ondoa tarehe',
		day: 'Siku ya %n% ya maisha yako mapya',
		dayShort: 'Siku ya %n%',
		since: 'Uliamini tarehe %d%.',
		trackLabel: 'Hatua muhimu',
		milestones: {
			week: 'Wiki moja na Yesu',
			month: 'Mwezi mmoja na Yesu',
			hundred: 'Siku mia moja na Yesu',
			year: 'Mwaka mmoja na Yesu'
		},
		milestoneBody: 'Umesoma, umeomba na umeendelea. Ndivyo kila Mkristo anavyokua.',
		save: 'Hifadhi kadi',
		send: 'Mtumie %name%',
		sendMessage:
			'Leo ni siku ya %n% ya maisha yangu mapya na Yesu. Asante kwa kunitumia ukurasa ule.',
		later: 'Si sasa'
	},
	sender: {
		heading: 'Ongeza jina lako na ujumbe',
		body: 'Ataona maneno yako juu ya ukurasa akifungua kiungo chako.',
		name: 'Jina lako',
		note: 'Ujumbe mfupi (si lazima)',
		linkLabel: 'Kiungo chako',
		copy: 'Nakili kiungo changu',
		copied: 'Kiungo kimenakiliwa',
		banner: '%name% amekutumia ukurasa huu'
	},
	baptism:
		'Uliza kanisa lako kuhusu kubatizwa. Ndivyo Wakristo walivyosema siku zote, mbele ya wengine, kwamba wao ni wa Yesu.',
	teens: 'Wewe ni kijana? Kuna mpango ulioandikwa kwa ajili yako.',
	startPlan: 'Anza Siku ya 1 usiku huu',
	planMeta: 'Mpya katika Imani: somo fupi moja kila siku kwa siku %n%.',
	firstBookEyebrow: 'Kitabu chako cha kwanza',
	firstBookWhy:
		'Kiliandikwa kwa ajili ya watu wanaopiga hatua zao za kwanza. Sura fupi na rahisi, zilizojaa habari njema.',
	readChapterOne: 'Soma Sura ya 1',
	chapterMinutes: 'Takriban dakika %m% kwa kila sura',
	share: 'Mtumie mtu ukurasa huu',
	shareHeading: 'Unamjua mtu aliyeamini hivi karibuni?',
	shareBody: 'Mtumie ukurasa huu. Hauna gharama yoyote, na anaweza kuanza usiku huu.',
	shareSubject: 'Mpya katika imani? Anza hapa',
	shareMessage:
		'Mpya katika imani? Ukurasa huu una kitabu cha kwanza, somo fupi moja kila siku kwa wiki zako za kwanza, na majibu rahisi kwa maswali makubwa. Ni bure kwenye simu yoyote, bila kujisajili:',
	invite: {
		copy: 'Nakili ujumbe',
		copied: 'Umenakiliwa',
		selected: 'Umechaguliwa: bonyeza Ctrl+C, au bonyeza kwa muda kisha Nakili.',
		announced: 'Ujumbe umenakiliwa',
		email: 'Barua pepe'
	},
	qr: {
		show: 'Msimbo wa QR',
		hide: 'Ficha msimbo wa QR',
		download: 'Pakua msimbo wa QR',
		alt: (what) => `Msimbo wa QR: ${what}`
	},
	flyer: {
		print: 'Chapisha kadi ya kukaribisha',
		eyebrow: 'Karibu katika familia',
		title: 'Wiki zako za kwanza pamoja na Yesu',
		line: 'Kitabu cha kwanza, somo fupi moja kila siku, na majibu rahisi kwa maswali makubwa.',
		scan: 'Piga picha kwa kamera ya simu yako, au fungua',
		free: 'Bure kusoma kwenye simu au kompyuta yoyote. Hakuna matangazo, na hakuna kujisajili.'
	},
	gift: {
		heading: 'Tuma kitabu cha kwanza, pamoja na ujumbe wako',
		body: 'Chagua kimoja kati ya vitabu vilivyo kwenye ukurasa huu na uongeze maneno machache yako. Watakifungua pamoja na ujumbe wako. Ni bure, na hawahitaji akaunti.',
		button: 'Tuma kitabu pamoja na ujumbe',
		choose: 'Kitabu kipi?'
	},

	steps: {
		heading: 'Siku zako saba za kwanza',
		note: 'Mambo madogo kwa wiki yako ya kwanza. Yawekee alama unapoyafanya. Hakuna haraka.',
		count: '%n% kati ya %m% yamekamilika',
		allDone: 'Yote yamekamilika. Endelea na somo fupi moja kila siku.',
		mark: 'Weka alama imekamilika',
		unmark: 'Ondoa alama',
		next: 'Inayofuata',
		print: 'Chapisha alama ya kitabu',
		items: {
			plan: ['Soma Siku ya 1 ya mpango', 'Somo fupi moja la kuanzia'],
			book: [
				'Fungua Sura ya 1 ya kitabu chako cha kwanza',
				'Hii hujiwekea alama yenyewe unapoanza kusoma'
			],
			pray: ['Omba kwa maneno yako mwenyewe', 'Mshukuru Mungu, na umweleze yaliyo moyoni mwako'],
			bible: ['Soma Yohana 1 katika Biblia', 'Yesu ni nani, tangu mwanzo wa Injili ya Yohana'],
			word: ['Jifunze neno moja kati ya yale kumi', 'Yako chini zaidi kwenye ukurasa huu'],
			tell: [
				'Mweleze mtu mmoja kwamba umeamini',
				'Rafiki, mtu wa familia yako, au aliyekutumia ukurasa huu'
			],
			church: ['Nenda kanisani Jumapili hii', 'Tafuta kanisa linalofundisha Biblia']
		}
	},
	pathHeading: 'Maswali saba ya kwanza, kwa mpangilio',
	pathNote: 'Kila moja ni somo fupi. Soma moja kila siku, au yote saba wiki hii.',
	pathStep: 'Hatua ya %n%',
	askingHeading: 'Maswali unayoweza kuwa nayo',
	askingNote: 'Kila Mkristo mpya huuliza maswali haya. Wewe si wa kwanza.',
	asking: {
		doubt: 'Bado nina mashaka',
		again: 'Nimekosea tena',
		now: 'Sasa nifanye nini?'
	},
	ladderHeading: 'Vitabu vya kuanzia',
	ladderNote: 'Visome kwa mpangilio huu. Kila kimoja kinajenga juu ya kilichotangulia.',
	rungs: ['Kwanza', 'Kisha', 'Baadaye'],
	simpler: 'Kwa maneno rahisi zaidi',
	bibleHeading: 'Kusoma Biblia',
	bibleBody:
		'Biblia ni maktaba ya vitabu 66. Huanzi kwenye ukurasa wa kwanza. Anza na Injili, habari ya Yesu, na mengine yatafunguka kutoka hapo.',
	bibleStart: 'Mahali pa kuanzia katika Biblia',
	bibleStory: 'Habari nzima kwa kikao kimoja',
	noBible: 'Huhitaji kuwa na Biblia. Kila mstari unaotajwa katika somo hufunguka kwa mguso mmoja.',
	wordsHeading: 'Maneno kumi ya kujua',
	wordsNote:
		'Wakristo hutumia maneno ambayo huenda hujawahi kuyasikia. Haya ni kumi muhimu zaidi, kila moja kwa sentensi moja rahisi.',
	wordsMore: 'Maneno yote, yameelezwa',
	dailyHeading: 'Dakika kumi kila siku',
	dailyNote: 'Tabia tatu ndogo zinazomfikisha Mkristo mpya mbali sana.',
	daily: {
		read: ['Soma', 'Somo fupi moja. Mpango unakuandalia, siku moja baada ya nyingine.'],
		pray: [
			'Omba',
			'Zungumza na Mungu kwa maneno yako mwenyewe. Kama hujui la kusema, omba zaburi.'
		],
		tell: ['Mweleze mtu', 'Mweleze mtu mmoja ulichosoma leo, au kilichobadilika ndani yako.']
	},
	churchHeading: 'Hukuumbwa kutembea peke yako',
	churchBody:
		'Wakristo hukua pamoja. Tafuta kanisa linalofundisha Biblia na kumhubiri Yesu, kisha uende Jumapili hii. Kama mtu fulani amekutumia ukurasa huu, muulize anasali wapi.',
	sermonsHeading: 'Wiki sita juu ya mambo ya msingi',
	sermonsNote:
		'Kuzaliwa upya, msamaha, uhakika wa wokovu na kukua katika neema, hubiri moja kila wiki. Kila moja lina maswali ya kujadili na rafiki.',
	livesHeading: 'Maisha yaliyoanza upya',
	livesNote:
		'Jinsi wengine walivyokuja kwenye imani, kwa maneno yao wenyewe. Wengi wao walihangaika kwanza.',
	friendsHeading: 'Marafiki waliotangulia mbele yako',
	friendsNote: 'Waandishi utakaokutana nao hapa. Kila mmoja wao aliwahi kuwa mpya katika imani.',
	plansHeading: 'Ukimaliza',
	plansNote: 'Mipango zaidi ya kusoma ili uendelee, somo fupi moja kila siku.',
	questionsHeading: 'Maswali ya Wakristo wapya',
	questions: [
		{
			q: 'Nimekuwa Mkristo hivi karibuni. Nianzie wapi?',
			a: 'Anza na mpango wa kusoma Mpya katika Imani: somo fupi moja kila siku kwa wiki zako za kwanza. Pamoja nao, soma Njia ya Kumwendea Mungu ya D. L. Moody, kitabu kifupi kilichoandikwa kwa ajili ya wanaopiga hatua zao za kwanza.'
		},
		{
			q: 'Je, ninahitaji kununua Biblia?',
			a: 'Si kwa kuanzia. Kila mstari katika masomo hufunguka kwa mguso, na Biblia nzima inaweza kusomwa bure kwenye Ochorus. Baadaye wengi hupenda kuwa na Biblia yao iliyochapishwa.'
		},
		{
			q: 'Je, nikiwa bado na mashaka?',
			a: 'Mashaka ni ya kawaida, hasa mwanzoni. Hayamaanishi kwamba imani yako si ya kweli. Zungumza na Mungu kuhusu hayo kwa uwazi, na uendelee na masomo ya kila siku.'
		},
		{
			q: 'Je, nikitenda dhambi tena?',
			a: 'Itatokea, kama ilivyowatokea Wakristo wote kabla yako. Msamaha wa Mungu haukomi. Mwambie, achana nayo, na uendelee mbele ukiwa na hakika kwamba Yeye husamehe.'
		},
		{
			q: 'Je, ni lazima niende kanisani?',
			a: 'Wakristo wameitwa kukua pamoja, kwa hiyo ndiyo, tafuta kanisa. Tafuta kanisa linalofundisha Biblia na kumhubiri Yesu. Kama mtu fulani amekutumia ukurasa huu, muulize anasali wapi.'
		},
		{
			q: 'Je, haya yote ni bure kweli?',
			a: 'Ndiyo. Kila kitabu, mpango wa kusoma na makala kwenye Ochorus ni bure kusoma, bila akaunti. Akaunti ya bure ni ya hiari: inahifadhi mahali ulipofikia kwenye vifaa vyako vyote.'
		}
	],
	closeHeading: 'Anza usiku huu',
	closeBody: 'Somo fupi moja linatosha kwa leo. Tutakuwa hapa kesho.',
	leaders: 'Unamsaidia mtu kupiga hatua zake za kwanza? Tazama Ochorus kwa waamini wapya'
};

export default copy;
