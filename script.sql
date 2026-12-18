ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN id SET DEFAULT nextval('financeiro.tb_nota_fiscal_id_seq'::regclass);

ALTER TABLE financeiro.tb_notafiscal ADD codigosituacao varchar(10) null;
ALTER TABLE financeiro.tb_notafiscal ADD descricaosituacao varchar(255) null;
ALTER TABLE financeiro.tb_notafiscal ADD codigoemitente varchar(10) null;
ALTER TABLE financeiro.tb_notafiscal ADD descricaoemitente varchar(255) null;
ALTER TABLE financeiro.tb_notafiscal ADD codigoindfinalidade varchar(10) null;
ALTER TABLE financeiro.tb_notafiscal ADD descricaoindfinalidade varchar(255) null;
ALTER TABLE financeiro.tb_notafiscal ADD codigoambientegerador varchar(10) null;
ALTER TABLE financeiro.tb_notafiscal ADD descricaoambientegerador varchar(255) null;
ALTER TABLE financeiro.tb_notafiscal ADD versaoaplicacao varchar(50) null;
ALTER TABLE financeiro.tb_notafiscal ADD versaoleiaute varchar(50) null;
ALTER TABLE financeiro.tb_notafiscal ADD numerodps varchar(60) null;
ALTER TABLE financeiro.tb_notafiscal ADD serie varchar(10) null;
ALTER TABLE financeiro.tb_notafiscal ADD versaodps varchar(10) null;
ALTER TABLE financeiro.tb_notafiscal ADD situacaosimplesnacional varchar(255) null;
ALTER TABLE financeiro.tb_notafiscal ADD descricaoregimeespecialtributacao varchar(255) null;
ALTER TABLE financeiro.tb_notafiscal ADD cofinsaliquota numeric(3,2) null;
ALTER TABLE financeiro.tb_notafiscal ADD cofinsdebitoapuracao numeric(15,2) null;

ALTER TABLE financeiro.tb_notafiscal RENAME COLUMN municipio TO nomecidadeprestador;
ALTER TABLE financeiro.tb_notafiscal ADD nomecidadetomador varchar(150) null;
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN codigoverificacao TYPE varchar(60) USING codigoverificacao::varchar(60);
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN descricaociop TYPE varchar(510) USING descricaociop::varchar(510);
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN codigoindicadoroperacao TYPE varchar(10) USING codigoindicadoroperacao::varchar(10);
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN versaodps TYPE varchar(10) USING versaodps::varchar(60);

ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN aliquota TYPE numeric(5, 2) USING aliquota::numeric(5, 2);
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN aliquotacbs TYPE numeric(5, 2) USING aliquotacbs::numeric(5, 2);
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN reducaoaliquotacbs TYPE numeric(5, 2) USING reducaoaliquotacbs::numeric(5, 2);
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN aliquotaefetivacbs TYPE numeric(5, 2) USING aliquotaefetivacbs::numeric(5, 2);
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN aliquotaibsestadual TYPE numeric(5, 2) USING aliquotaibsestadual::numeric(5, 2);
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN reducaoaliquotaibsestadual TYPE numeric(5, 2) USING reducaoaliquotaibsestadual::numeric(5, 2);
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN aliquotaefetivaibsestadual TYPE numeric(5, 2) USING aliquotaefetivaibsestadual::numeric(5, 2);
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN aliquotaibsmunicipal TYPE numeric(5, 2) USING aliquotaibsmunicipal::numeric(5, 2);
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN reducaoaliquotaibsmunicipal TYPE numeric(5, 2) USING reducaoaliquotaibsmunicipal::numeric(5, 2);
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN aliquotaefetivaibsmunicipal TYPE numeric(5, 2) USING aliquotaefetivaibsmunicipal::numeric(5, 2);
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN pisaliquota TYPE numeric(5, 2) USING pisaliquota::numeric(5, 2);
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN aliquotasimplesnacional TYPE numeric(5, 2) USING aliquotasimplesnacional::numeric(5, 2);
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN cofinsaliquota TYPE numeric(5, 2) USING cofinsaliquota::numeric(5, 2);

ALTER TABLE financeiro.tb_notafiscal drop column codigoindicadorfinalidadenfse;

ALTER TABLE financeiro.tb_notafiscal ADD codigoindicadorfinalidadenfse integer null;


ALTER TABLE financeiro.tb_notafiscal ADD pais varchar(60) null;
ALTER TABLE financeiro.tb_notafiscal ADD municipio varchar(150) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD codigoctn varchar(10) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD descricaoctn varchar(255) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD codigoctm varchar(10) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD descricaoctm varchar(255) NULL;
ALTER TABLE financeiro.tb_notafiscal ALTER COLUMN codigonbs TYPE varchar(10) USING codigonbs::varchar(10);
ALTER TABLE financeiro.tb_notafiscal ADD descricaonbs varchar(255) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD numerodocumentoresponsabilidade varchar(150) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD documentoreferencia varchar(150) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD informacoescomplementares varchar(4000) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD numerotipodocumento varchar(255) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD itensdocumento varchar(4000) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD codigotributavel varchar(10) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD descricaotributavel varchar(255) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD municipioincidencia varchar(255) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD tipoimunidade varchar(255) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD suspensaoissqn varchar(100) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD numeroprocessosuspensao varchar(60) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD beneficiomunicipal varchar(100) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD descontoincondicionado numeric(15,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD descontocondicionado numeric(15,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD totalajustesbcissqn numeric(15,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD totalbeneficiomunicipal numeric(15,2) NULL;

ALTER TABLE financeiro.tb_notafiscal ADD descricaoretencao varchar(255) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD descricaocst varchar(255) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD codigocct varchar(10) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD descricaocct varchar(255) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD descricaociop varchar(255) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD basecalculoibscbs numeric(15,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD valoresajustebcibscbs numeric(15,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD valoresreembrepasseressarc numeric(15,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD valoresajustebclocacaoimoveis numeric(15,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD aliquotacbs numeric(3,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD reducaoaliquotacbs numeric(3,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD aliquotaefetivacbs numeric(3,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD cbstotal numeric(15,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD aliquotaibsestadual numeric(3,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD reducaoaliquotaibsestadual numeric(3,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD aliquotaefetivaibsestadual numeric(3,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD valoribsestadual numeric(15,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD aliquotaibsmunicipal numeric(3,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD reducaoaliquotaibsmunicipal numeric(3,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD aliquotaefetivaibsmunicipal numeric(3,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD valoribsmunicipal numeric(15,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD valoribstotal numeric(15,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD codigopis varchar(10) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD descricaopis varchar(255) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD basecalculopiscofins numeric(15,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD pisaliquota numeric(3,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD pisdebitoapuracao numeric(15,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD codigodescricaocontribuicoes varchar(10) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD descricaocontribuicoes varchar(255) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD irpf numeric(15,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD contribuicoessociaisretidas numeric(15,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD contribuicaoprevidenciariaretida numeric(15,2) NULL;

ALTER TABLE financeiro.tb_notafiscal ADD valortototalnfse numeric(15,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD aliquotasimplesnacional numeric(3,2) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD autorcancelamento varchar(255) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD dataregistrocancelamento timestamp NULL;
ALTER TABLE financeiro.tb_notafiscal ADD numeropedidocancelamento varchar(20) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD codigojustificativacancelamento varchar(10) NULL;
ALTER TABLE financeiro.tb_notafiscal ADD descricaojustificativacancelamento varchar(255) NULL;



-- financeiro.tb_notafiscal definition

-- Drop table

-- DROP TABLE financeiro.tb_notafiscal;

CREATE TABLE financeiro.tb_notafiscal (
	id int8 DEFAULT nextval('financeiro.tb_nota_fiscal_id_seq'::regclass) NOT NULL,
	numero varchar(10) NULL,
	codigoverificacao varchar(60) NOT NULL,
	dataemissao timestamptz NOT NULL,
	naturezaoperacao int4 NULL,
	regimeespecialtributacao int4 NULL,
	optantesimplesnacional int4 NULL,
	incentivadorcultural int4 NULL,
	competencia date NOT NULL,
	valorservicos numeric(15, 2) NOT NULL,
	issretido int4 NULL,
	valoriss numeric(15, 2) NULL,
	basecalculo numeric(15, 2) NULL,
	aliquota numeric(5, 2) NULL,
	valorliquidonfse numeric(15, 2) NULL,
	valorissretido numeric(15, 2) NULL,
	itemlistaservico int4 NULL,
	codigotributacaomunicipio int4 NULL,
	discriminacao varchar(4000) NULL,
	municipioprestacaoservico int4 NULL,
	valorcredito numeric(15, 2) NULL,
	cnpjprestador varchar(14) NULL,
	inscricaomunicipalprestador int4 NULL,
	razaosocialprestador varchar(255) NULL,
	enderecoprestador varchar(255) NULL,
	numeroprestador varchar(50) NULL,
	bairroprestador varchar(60) NULL,
	cidadeprestador varchar(100) NULL,
	estadoprestador varchar(2) NULL,
	cepprestador varchar(8) NULL,
	telefoneprestador varchar(16) NULL,
	emailprestador varchar(255) NULL,
	cpftomador varchar(11) NULL,
	razaosocialtomador varchar(255) NULL,
	enderecotomador varchar(255) NULL,
	numerotomador varchar(50) NULL,
	bairrotomador varchar(60) NULL,
	cidadetomador varchar(100) NULL,
	estadotomador varchar(2) NULL,
	ceptomador varchar(8) NULL,
	telefonetomador varchar(16) NULL,
	emailtomador varchar(255) NULL,
	codigomunicipiogerador int4 NULL,
	estadomunicipiogerador varchar(2) NULL,
	cnpjtomador varchar(14) NULL,
	datacancelamento timestamptz NULL,
	motivocancelamento varchar(4000) NULL,
	inscricaomunicipaltomador int4 NULL,
	identificacaotomador varchar(15) NULL,
	chaveacesso varchar(60) NULL,
	situacaoadn varchar(155) NULL,
	codigocnae varchar(10) NULL,
	codigonbs varchar(10) NULL,
	complementoprestador varchar(150) NULL,
	codigoindicadoroperacaousoconsumopessoal int4 NULL,
	codigoindicadoroperacao varchar(10) NULL,
	inddest int4 NULL,
	cst varchar(5) NULL,
	codigoclasstrib varchar(10) NULL,
	complementotomador varchar(150) NULL,
	codigomunicipioprestador varchar(10) NULL,
	codigomunicipiotomador varchar(10) NULL,
	descricaonbs varchar(255) NULL,
	numerodocumentoresponsabilidade varchar(150) NULL,
	documentoreferencia varchar(150) NULL,
	informacoescomplementares varchar(4000) NULL,
	numerotipodocumento varchar(255) NULL,
	itensdocumento varchar(4000) NULL,
	codigotributavel varchar(10) NULL,
	descricaotributavel varchar(255) NULL,
	municipioincidencia varchar(255) NULL,
	tipoimunidade varchar(255) NULL,
	suspensaoissqn varchar(100) NULL,
	numeroprocessosuspensao varchar(60) NULL,
	beneficiomunicipal varchar(100) NULL,
	descontoincondicionado numeric(15, 2) NULL,
	descontocondicionado numeric(15, 2) NULL,
	totalajustesbcissqn numeric(15, 2) NULL,
	totalbeneficiomunicipal numeric(15, 2) NULL,
	descricaoretencao varchar(255) NULL,
	descricaocst varchar(255) NULL,
	codigocct varchar(10) NULL,
	descricaocct varchar(255) NULL,
	descricaociop varchar(510) NULL,
	basecalculoibscbs numeric(15, 2) NULL,
	valoresajustebcibscbs numeric(15, 2) NULL,
	valoresreembrepasseressarc numeric(15, 2) NULL,
	valoresajustebclocacaoimoveis numeric(15, 2) NULL,
	aliquotacbs numeric(5, 2) NULL,
	reducaoaliquotacbs numeric(5, 2) NULL,
	aliquotaefetivacbs numeric(5, 2) NULL,
	cbstotal numeric(15, 2) NULL,
	aliquotaibsestadual numeric(5, 2) NULL,
	reducaoaliquotaibsestadual numeric(5, 2) NULL,
	aliquotaefetivaibsestadual numeric(5, 2) NULL,
	valoribsestadual numeric(15, 2) NULL,
	aliquotaibsmunicipal numeric(5, 2) NULL,
	reducaoaliquotaibsmunicipal numeric(5, 2) NULL,
	aliquotaefetivaibsmunicipal numeric(5, 2) NULL,
	valoribsmunicipal numeric(15, 2) NULL,
	valoribstotal numeric(15, 2) NULL,
	codigopis varchar(10) NULL,
	descricaopis varchar(255) NULL,
	basecalculopiscofins numeric(15, 2) NULL,
	pisaliquota numeric(5, 2) NULL,
	pisdebitoapuracao numeric(15, 2) NULL,
	codigodescricaocontribuicoes varchar(10) NULL,
	descricaocontribuicoes varchar(255) NULL,
	irpf numeric(15, 2) NULL,
	contribuicoessociaisretidas numeric(15, 2) NULL,
	contribuicaoprevidenciariaretida numeric(15, 2) NULL,
	valortototalnfse numeric(15, 2) NULL,
	aliquotasimplesnacional numeric(5, 2) NULL,
	autorcancelamento varchar(255) NULL,
	dataregistrocancelamento timestamp NULL,
	numeropedidocancelamento varchar(20) NULL,
	codigojustificativacancelamento varchar(10) NULL,
	descricaojustificativacancelamento varchar(255) NULL,
	pais varchar(60) NULL,
	nomecidadeprestador varchar(150) NULL,
	codigoctn varchar(10) NULL,
	descricaoctn varchar(255) NULL,
	codigoctm varchar(10) NULL,
	descricaoctm varchar(255) NULL,
	codigosituacao varchar(10) NULL,
	descricaosituacao varchar(255) NULL,
	codigoemitente varchar(10) NULL,
	descricaoemitente varchar(255) NULL,
	codigoindfinalidade varchar(10) NULL,
	descricaoindfinalidade varchar(255) NULL,
	codigoambientegerador varchar(10) NULL,
	descricaoambientegerador varchar(255) NULL,
	versaoaplicacao varchar(50) NULL,
	versaoleiaute varchar(50) NULL,
	numerodps varchar(60) NULL,
	serie varchar(10) NULL,
	versaodps varchar(10) NULL,
	situacaosimplesnacional varchar(255) NULL,
	descricaoregimeespecialtributacao varchar(255) NULL,
	cofinsaliquota numeric(5, 2) NULL,
	cofinsdebitoapuracao numeric(15, 2) NULL,
	nomecidadetomador varchar(150) NULL,
	CONSTRAINT tb_notafiscal_pkey PRIMARY KEY (id)
);