import type { NewFaithCopy } from './types';

const copy: NewFaithCopy = {
	seoTitle: 'Novo na Fé: suas primeiras semanas como cristão',
	seoDescription:
		'Acabou de se tornar cristão? Comece aqui: uma leitura curta por dia, um primeiro livro claro e respostas simples às perguntas de todo novo crente. Grátis, sem conta.',
	eyebrow: 'Novo na Fé',
	title: 'Bem-vindo. Você acabou de começar.',
	letter: [
		'Se você colocou há pouco a sua confiança em Jesus, esta página é para você.',
		'Você ainda não precisa saber muito. No começo, ninguém sabe. A vida cristã se aprende um dia de cada vez, e as pessoas destas estantes aprenderam do mesmo jeito que você vai aprender.',
		'Então comece pequeno. Faça uma leitura curta esta noite, ore com as suas próprias palavras e volte amanhã. Vamos atravessar as próximas semanas um passo de cada vez.'
	],
	free: 'Tudo aqui é grátis, em qualquer celular. Você não precisa de conta.',
	startPlan: 'Comece o dia 1 esta noite',
	planMeta: 'Novo na Fé: uma leitura curta por dia durante %n% dias.',
	firstBookEyebrow: 'Seu primeiro livro',
	firstBookWhy:
		'Escrito para quem está dando os primeiros passos. Capítulos curtos e simples, cheios de boas notícias.',
	readChapterOne: 'Ler o capítulo 1',
	chapterMinutes: 'Cerca de %m% minutos por capítulo',
	share: 'Enviar esta página para alguém',
	shareHeading: 'Conhece alguém que acabou de crer?',
	shareBody: 'Envie esta página. Não custa nada, e a pessoa pode começar ainda hoje à noite.',
	shareSubject: 'Novo na fé? Comece aqui',
	shareMessage:
		'Novo na fé? Esta página tem um primeiro livro, uma leitura curta por dia para as suas primeiras semanas e respostas simples às grandes perguntas. É grátis em qualquer celular, sem cadastro:',
	invite: {
		copy: 'Copiar a mensagem',
		copied: 'Copiado',
		selected: 'Selecionado: pressione Ctrl+C, ou toque e segure e escolha Copiar.',
		announced: 'Mensagem copiada',
		email: 'E-mail'
	},
	qr: {
		show: 'Código QR',
		hide: 'Ocultar o código QR',
		download: 'Baixar o código QR',
		alt: (what) => `Código QR: ${what}`
	},
	flyer: {
		print: 'Imprimir um cartão de boas-vindas',
		eyebrow: 'Bem-vindo à família',
		title: 'Suas primeiras semanas com Jesus',
		line: 'Um primeiro livro, uma leitura curta por dia e respostas simples às grandes perguntas.',
		scan: 'Aponte a câmera do celular, ou abra',
		free: 'Grátis em qualquer celular ou computador. Sem anúncios e sem cadastro.'
	},
	gift: {
		heading: 'Envie um primeiro livro, com um recado seu',
		body: 'Escolha um dos livros desta página e escreva algumas palavras suas. A pessoa vai abri-lo com o seu recado. É grátis e não precisa de conta.',
		button: 'Enviar um livro com um recado',
		choose: 'Qual livro?',
		after: 'Novo na fé? Comece aqui'
	},

	steps: {
		heading: 'Seus primeiros sete dias',
		note: 'Pequenas coisas para a sua primeira semana. Marque conforme for fazendo. Sem pressa.',
		count: '%n% de %m% feitas',
		allDone: 'Tudo feito. Continue com uma leitura curta por dia.',
		mark: 'Marcar como feito',
		unmark: 'Marcar como não feito',
		items: {
			plan: ['Leia o dia 1 do plano', 'Uma leitura curta para começar'],
			book: [
				'Abra o capítulo 1 do seu primeiro livro',
				'Isto se marca sozinho quando você começa a ler'
			],
			pray: [
				'Ore com as suas próprias palavras',
				'Agradeça a Deus e conte a Ele o que está no seu coração'
			],
			bible: ['Leia João 1 na Bíblia', 'Quem é Jesus, desde o início do Evangelho de João'],
			word: ['Aprenda uma das dez palavras', 'Estão mais abaixo nesta página'],
			tell: [
				'Conte a uma pessoa que você crê',
				'Um amigo, alguém da família ou quem lhe enviou esta página'
			],
			church: ['Vá à igreja neste domingo', 'Procure uma que ensine a Bíblia']
		}
	},
	pathHeading: 'Sete primeiras perguntas, em ordem',
	pathNote: 'Cada uma é uma leitura curta. Leia uma por dia, ou as sete nesta semana.',
	pathStep: 'Passo %n%',
	askingHeading: 'Perguntas que você talvez esteja fazendo',
	askingNote: 'Todo cristão novo faz essas perguntas. Você não é o primeiro.',
	asking: {
		doubt: 'Ainda tenho dúvidas',
		again: 'Errei de novo',
		now: 'E agora, o que eu faço?'
	},
	ladderHeading: 'Livros para começar',
	ladderNote: 'Leia nesta ordem. Cada um se apoia no anterior.',
	rungs: ['Primeiro', 'Depois', 'Em seguida'],
	simpler: 'Em palavras mais simples',
	bibleHeading: 'Lendo a Bíblia',
	bibleBody:
		'A Bíblia é uma biblioteca de 66 livros. Não se começa pela primeira página. Comece por um Evangelho, a história de Jesus, e deixe o resto se abrir a partir dali.',
	bibleStart: 'Por onde começar na Bíblia',
	bibleStory: 'A história inteira de uma só vez',
	noBible:
		'Você não precisa ter uma Bíblia. Cada versículo citado numa leitura se abre com um toque.',
	wordsHeading: 'Dez palavras para conhecer',
	wordsNote:
		'Os cristãos usam algumas palavras que talvez você nunca tenha ouvido. Aqui estão as dez mais importantes, cada uma numa frase simples.',
	wordsMore: 'Todas as palavras, explicadas',
	dailyHeading: 'Dez minutos por dia',
	dailyNote: 'Três pequenos hábitos que levam um cristão novo muito longe.',
	daily: {
		read: ['Leia', 'Uma leitura curta. O plano prepara para você, um dia de cada vez.'],
		pray: [
			'Ore',
			'Fale com Deus com as suas próprias palavras. Se não souber o que dizer, ore um salmo.'
		],
		tell: ['Conte', 'Conte a uma pessoa o que você leu hoje, ou o que mudou em você.']
	},
	churchHeading: 'Você não foi feito para caminhar sozinho',
	churchBody:
		'Os cristãos crescem juntos. Procure uma igreja que ensine a Bíblia e fale de Jesus, e vá neste domingo. Se alguém lhe enviou esta página, pergunte a essa pessoa qual igreja ela frequenta.',
	sermonsHeading: 'Seis semanas sobre o essencial',
	sermonsNote:
		'O novo nascimento, o perdão, a certeza da salvação e o crescimento na graça, um sermão por semana. Cada um traz perguntas para conversar com um amigo.',
	livesHeading: 'Vidas que recomeçaram',
	livesNote: 'Como outros chegaram à fé, com as suas próprias palavras. Muitos lutaram antes.',
	friendsHeading: 'Amigos que foram na sua frente',
	friendsNote: 'Os autores que você vai conhecer aqui. Cada um deles já foi novo na fé um dia.',
	plansHeading: 'Quando terminar',
	plansNote: 'Mais planos de leitura para continuar, uma leitura curta por dia.',
	questionsHeading: 'Perguntas de cristãos novos',
	questions: [
		{
			q: 'Acabei de me tornar cristão. Por onde começo?',
			a: 'Comece pelo plano de leitura Novo na Fé: uma leitura curta por dia nas suas primeiras semanas. Junto com ele, leia O Caminho para Deus, de D. L. Moody, um livro curto escrito para quem está dando os primeiros passos.'
		},
		{
			q: 'Preciso comprar uma Bíblia?',
			a: 'Para começar, não. Cada versículo das leituras se abre com um toque, e a Bíblia inteira pode ser lida de graça no Ochorus. Com o tempo, muitos gostam de ter a sua própria Bíblia impressa.'
		},
		{
			q: 'E se eu ainda tiver dúvidas?',
			a: 'Dúvidas são comuns, principalmente no começo. Elas não significam que a sua fé não é real. Fale sobre elas com Deus com sinceridade e continue com as leituras de cada dia.'
		},
		{
			q: 'E se eu pecar de novo?',
			a: 'Vai acontecer, como aconteceu com todos os cristãos antes de você. O perdão de Deus não acaba. Confesse a Ele, afaste-se disso e siga em frente, certo de que Ele perdoa.'
		},
		{
			q: 'Eu preciso ir à igreja?',
			a: 'Os cristãos são chamados a crescer juntos, então sim, procure uma. Procure uma igreja que ensine a Bíblia e fale de Jesus. Se alguém lhe enviou esta página, pergunte qual igreja essa pessoa frequenta.'
		},
		{
			q: 'Tudo isto é mesmo grátis?',
			a: 'Sim. Todos os livros, planos de leitura e artigos do Ochorus são grátis para ler, sem conta. Uma conta gratuita é opcional: ela guarda o seu lugar em todos os seus aparelhos.'
		}
	],
	closeHeading: 'Comece esta noite',
	closeBody: 'Uma leitura curta basta por hoje. Estaremos aqui amanhã.',
	leaders: 'Está ajudando alguém a dar os primeiros passos? Veja o Ochorus para novos crentes'
};

export default copy;
