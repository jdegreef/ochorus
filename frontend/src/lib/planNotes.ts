/**
 * A plan's own note: the reason behind its shape, in a few sentences, shown
 * on the plan page between the hero and the days. Most plans need none — the
 * description says what they are. The New Testament year's order is its whole
 * point and is not the order anyone expects, so it says why.
 *
 * Per plan and per language, like the plan's own prose: a language with no
 * entry shows no note (never the English one on a translated page). The
 * translations are AI-drafted with the plan's description and reviewed with it.
 */
export interface PlanNote {
	title: string;
	body: string;
}

export const PLAN_NOTES: Readonly<Record<string, Readonly<Record<string, PlanNote>>>> = {
	'new-testament-gospels-woven': {
		en: {
			title: 'Why weave the Gospels through the year?',
			body: 'Read straight through, the New Testament gives you the life of Jesus four times in its first months and then not again. Here you meet him four times, spread across the year: Matthew, then Mark, then Luke, then John. Acts follows Matthew, so the story of the church begins where the Gospel ends, and each group of letters is read while his words are still fresh.'
		},
		es: {
			title: '¿Por qué repartir los Evangelios a lo largo del año?',
			body: 'Leído de corrido, el Nuevo Testamento presenta la vida de Jesús cuatro veces en los primeros meses y luego ya no vuelve a ella. Aquí te encuentras con él cuatro veces, repartidas por el año: Mateo, luego Marcos, luego Lucas y luego Juan. Hechos sigue a Mateo, de modo que la historia de la iglesia empieza donde termina el Evangelio, y cada grupo de cartas se lee con sus palabras todavía frescas.'
		},
		fr: {
			title: 'Pourquoi répartir les Évangiles au fil de l’année ?',
			body: 'Lu d’une traite, le Nouveau Testament donne la vie de Jésus quatre fois dans les premiers mois, puis n’y revient plus. Ici, vous le rencontrez quatre fois, au fil de l’année : Matthieu, puis Marc, puis Luc, puis Jean. Les Actes suivent Matthieu, si bien que l’histoire de l’Église commence là où l’Évangile s’achève, et chaque groupe de lettres se lit alors que ses paroles sont encore fraîches.'
		},
		pt: {
			title: 'Por que distribuir os Evangelhos ao longo do ano?',
			body: 'Lido de seguida, o Novo Testamento apresenta a vida de Jesus quatro vezes nos primeiros meses e depois não volta a ela. Aqui você se encontra com ele quatro vezes, ao longo do ano: Mateus, depois Marcos, depois Lucas e depois João. Atos vem depois de Mateus, de modo que a história da igreja começa onde o Evangelho termina, e cada grupo de cartas é lido com as palavras dele ainda frescas.'
		},
		ru: {
			title: 'Почему Евангелия распределены по всему году?',
			body: 'Если читать подряд, Новый Завет четыре раза рассказывает о жизни Иисуса в первые месяцы и больше к ней не возвращается. Здесь вы встречаетесь с Ним четыре раза в течение года: Матфей, затем Марк, затем Лука, затем Иоанн. Деяния идут за Матфеем, так что история церкви начинается там, где заканчивается Евангелие, а каждую группу посланий вы читаете, пока Его слова ещё свежи в памяти.'
		},
		sw: {
			title: 'Kwa nini Injili zimeenezwa mwaka mzima?',
			body: 'Likisomwa moja kwa moja, Agano Jipya linakupa maisha ya Yesu mara nne katika miezi ya kwanza, kisha halirudi tena. Hapa unakutana naye mara nne katika mwaka mzima: Mathayo, kisha Marko, kisha Luka, kisha Yohana. Matendo yanafuata Mathayo, hivyo habari ya kanisa inaanzia pale Injili inapoishia, na kila kundi la nyaraka linasomwa maneno yake yakiwa bado mapya moyoni.'
		},
		am: {
			title: 'ወንጌላት በዓመቱ ሁሉ የተሰራጩት ለምንድን ነው?',
			body: 'አዲስ ኪዳን በተከታታይ ሲነበብ የኢየሱስን ሕይወት በመጀመሪያዎቹ ወራት አራት ጊዜ ያቀርባል፤ ከዚያ በኋላ ግን አይመለስበትም። እዚህ ግን በዓመቱ ውስጥ አራት ጊዜ ያገኙታል፦ ማቴዎስ፣ ከዚያ ማርቆስ፣ ከዚያ ሉቃስ፣ ከዚያም ዮሐንስ። የሐዋርያት ሥራ ማቴዎስን ይከተላል፤ ስለዚህ የቤተ ክርስቲያን ታሪክ ወንጌሉ ካበቃበት ይጀምራል፤ እያንዳንዱ የመልእክቶች ክፍልም ቃሎቹ ገና ትኩስ ሳሉ ይነበባል።'
		},
		zh: {
			title: '为什么把四福音穿插在全年之中？',
			body: '按顺序通读，新约在头几个月里四次讲述耶稣的生平，之后就不再回到这里。在这个计划中，你会在一年里四次与他相遇：马太福音，然后马可福音、路加福音、约翰福音。使徒行传紧接马太福音，教会的故事就从福音书结束的地方开始；每一组书信，都在他的话语记忆犹新时阅读。'
		}
	}
};

/** A plan's note in `language`, or null. */
export const planNote = (slug: string, language: string): PlanNote | null => PLAN_NOTES[slug]?.[language] ?? null;
