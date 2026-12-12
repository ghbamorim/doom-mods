// =====================================================================
//  FORTE04 - O Grande Corredor
//  Interruptores, barris, onda de explosões e emboscadas do labirinto.
//  O mapa e as constantes (Forte04Dados) são gerados por forte04.py.
// =====================================================================

// ---------------------------------------------------------------------
// Barris do corredor: só o jogador (ou outro barril) consegue detoná-los.
// Assim nenhum barril explode sozinho por bola de fogo de imp durante a revelação.
// ---------------------------------------------------------------------
class ProtecaoBarril : Inventory
{
	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		+INVENTORY.UNCLEARABLE
	}

	override void ModifyDamage(int damage, Name damageType, out int newdamage, bool passive, Actor inflictor, Actor source, int flags)
	{
		if (!passive || damage <= 0) return;
		if (inflictor && inflictor.FindInventory("ProtecaoBarril")) return;   // corrente de barris
		if (source && source.player) return;                                  // tiro do jogador
		if (source && source.bIsMonster && source.bCountKill) newdamage = 0;  // inimigos não detonam
	}
}

// ---------------------------------------------------------------------
// Bola de fogo da onda (só efeito visual; o dano é tratado pelo handler)
// ---------------------------------------------------------------------
class OndaFogo : Actor
{
	Default
	{
		+NOBLOCKMAP
		+NOGRAVITY
		+NOINTERACTION
		+FORCEXYBILLBOARD
		RenderStyle "Add";
		Alpha 0.95;
		Scale 2.4;
	}
	States
	{
	Spawn:
		MISL B 6 Bright;
		MISL C 5 Bright;
		MISL D 5 Bright;
		Stop;
	}
}

class Forte04Eventos : EventHandler
{
	enum EEstado
	{
		E_INICIO,      // interruptor 1 disponível
		E_REVELANDO,   // galerias abrindo, plataformas e mureta subindo
		E_PRONTO,      // interruptor 2 disponível
		E_ONDA,        // reação em cadeia em andamento
		E_FIM_ONDA,    // a onda chegou ao início: espera os últimos barris
		E_LIBERADO,    // interruptor 3 disponível
		E_MOTO         // garagem aberta
	};

	const VELOCIDADE_ONDA = 9.;          // unidades por tic (~315 por segundo)
	const TEMPO_MIN_REVELACAO = 35 * 4;
	const TEMPO_MAX_REVELACAO = 35 * 12;

	bool ativo;
	int estado;
	int tempoEstado;
	bool explodiuCedo;
	bool hordasBloqueadas;
	bool avisouChave;
	bool impsPendentes;
	double frente;
	Array<Actor> barris;
	Array<bool> emboscadaAberta;
	class<Actor> classeBarril;

	static clearscope bool SemHordas()
	{
		let h = Forte04Eventos(EventHandler.Find("Forte04Eventos"));
		return h && h.ativo && h.hordasBloqueadas;
	}

	bool EhBarril(Actor a)
	{
		return a && (a is "ExplosiveBarrel" || (classeBarril && a.GetClass() == classeBarril));
	}

	// área de controle: daqui para leste. A mureta cobre só a metade sul dela.
	static bool NaAreaDeControle(Actor a)
	{
		return a.pos.x >= Forte04Dados.CORR_X1;
	}

	static bool Abrigado(Actor a)
	{
		return NaAreaDeControle(a) && a.pos.y < Forte04Dados.MURETA_Y1;
	}

	// quem assiste do lado aberto leva o impacto das primeiras explosões
	void Impacto(PlayerPawn pm, int dano)
	{
		if (pm.health <= 0 || !NaAreaDeControle(pm) || Abrigado(pm)) return;
		pm.DamageMobj(null, null, dano, 'OndaMortal', DMG_FORCED);
		pm.A_Quake(8, 10, 0, 4000, "");
	}

	static bool NoCorredor(Actor a)
	{
		return a.pos.x >= Forte04Dados.CORR_X0 - 16 && a.pos.x < Forte04Dados.CORR_X1
			&& a.pos.y >= Forte04Dados.CORR_Y0 && a.pos.y <= Forte04Dados.CORR_Y1;
	}

	override void WorldLoaded(WorldEvent e)
	{
		ativo = level.MapName ~== "FORTE04";
		if (!ativo) return;
		classeBarril = Actor.GetReplacement("ExplosiveBarrel");
		if (e.IsSaveGame) return;
		estado = E_INICIO;
		emboscadaAberta.Clear();
		for (int i = 0; i < Forte04Dados.EMB_TAG.Size(); i++) emboscadaAberta.Push(false);
		let it = ThinkerIterator.Create("Actor");
		Actor a;
		while (a = Actor(it.Next())) if (EhBarril(a)) a.GiveInventory("ProtecaoBarril", 1);
		LuzTag(Forte04Dados.TAG_GALERIA, 0);
		LuzTag(Forte04Dados.TAG_NICHO1, 224);
		LuzTag(Forte04Dados.TAG_NICHO2, 72);
		LuzTag(Forte04Dados.TAG_NICHO3, 72);
	}

	override void WorldThingSpawned(WorldEvent e)
	{
		if (ativo && EhBarril(e.Thing)) e.Thing.GiveInventory("ProtecaoBarril", 1);
	}

	override void WorldThingDied(WorldEvent e)
	{
		if (!ativo || !EhBarril(e.Thing)) return;
		if (estado >= E_REVELANDO && estado < E_ONDA) explodiuCedo = true;
	}

	void LuzTag(int tag, int luz)
	{
		let it = level.CreateSectorTagIterator(tag);
		int i;
		while ((i = it.Next()) >= 0) level.sectors[i].SetLightLevel(luz);
	}

	bool TagMovendo(int tag, bool teto)
	{
		let it = level.CreateSectorTagIterator(tag);
		int i;
		while ((i = it.Next()) >= 0)
		{
			if (level.sectors[i].PlaneMoving(teto ? Sector.ceiling : Sector.floor)) return true;
		}
		return false;
	}

	PlayerPawn Jogador()
	{
		for (int i = 0; i < MAXPLAYERS; i++)
			if (playeringame[i] && players[i].mo) return players[i].mo;
		return null;
	}

	void Mensagem(PlayerPawn pm, String txt, double tempo = 4)
	{
		if (pm) pm.A_Print(txt, tempo);
	}

	// ----- interruptores -----
	override void WorldLinePreActivated(WorldEvent e)
	{
		if (!ativo) return;
		let l = e.ActivatedLine;
		if (!l || l.special != 80 || l.args[0] < 901 || l.args[0] > 903) return;
		e.ShouldActivate = false;              // a lógica é toda daqui
		let pm = PlayerPawn(e.Thing);
		if (!pm) return;
		Interruptor(pm, l, l.args[0] - 900);
	}

	void Apertar(PlayerPawn pm, Line l)
	{
		let lado = l.sidedef[Line.front];
		String nome = TexMan.GetName(lado.GetTexture(Side.mid));
		if (nome.Left(3) ~== "SW1")
		{
			nome = "SW2" .. nome.Mid(3);
			lado.SetTexture(Side.mid, TexMan.CheckForTexture(nome, TexMan.Type_Wall));
		}
		pm.A_StartSound("switches/normbutn", CHAN_AUTO);
	}

	void Recusar(PlayerPawn pm, String txt)
	{
		pm.A_StartSound("*usefail", CHAN_VOICE);
		Mensagem(pm, txt, 3);
	}

	void Interruptor(PlayerPawn pm, Line l, int n)
	{
		if (n == 1)
		{
			if (estado != E_INICIO) { Recusar(pm, "O primeiro interruptor ja foi acionado."); return; }
			Apertar(pm, l);
			Revelar(pm);
		}
		else if (n == 2)
		{
			if (estado == E_INICIO) { Recusar(pm, "Nada acontece.\nAcione o primeiro interruptor antes."); return; }
			if (estado == E_REVELANDO) { Recusar(pm, "Ainda nao: as galerias e as plataformas\nestao terminando de abrir."); return; }
			if (estado != E_PRONTO) { Recusar(pm, "O segundo interruptor ja foi acionado."); return; }
			Apertar(pm, l);
			hordasBloqueadas = true;
			if (explodiuCedo)
			{
				// os barris já foram detonados a tiro: o interruptor só libera o terceiro
				Mensagem(pm, "Os barris ja explodiram.\nO terceiro interruptor esta liberado.");
				Liberar(pm, false);
			}
			else IniciarOnda(pm);
		}
		else if (n == 3)
		{
			if (estado < E_LIBERADO) { Recusar(pm, "Bloqueado ate a reacao em cadeia terminar."); return; }
			if (estado == E_MOTO) { Recusar(pm, "A garagem ja esta aberta."); return; }
			Apertar(pm, l);
			estado = E_MOTO;
			level.ExecuteSpecial(11, pm, null, false, Forte04Dados.TAG_PORTA_MOTO, 16);   // Door_Open
			LuzTag(Forte04Dados.TAG_NICHO3, 160);
			Mensagem(pm, "\cdA garagem abriu!\c- Pegue a chave amarela e suba na moto.\nA saida fica no inicio do corredor.", 5);
		}
	}

	// ----- interruptor 1: revelação -----
	void Revelar(PlayerPawn pm)
	{
		estado = E_REVELANDO;
		tempoEstado = level.time;
		LuzTag(Forte04Dados.TAG_NICHO1, 160);
		level.ExecuteSpecial(11, pm, null, false, Forte04Dados.TAG_SECRETA, 8);                                    // Door_Open
		level.ExecuteSpecial(23, pm, null, false, Forte04Dados.TAG_PLATAFORMA, 6, Forte04Dados.ALTURA_PLATAFORMA); // Floor_RaiseByValue
		level.ExecuteSpecial(23, pm, null, false, Forte04Dados.TAG_MURETA, 4, Forte04Dados.ALTURA_MURETA);
		// cada plataforma traz dois barris
		for (int i = 0; i < Forte04Dados.PLAT_X.Size(); i++)
		{
			vector2 c = (Forte04Dados.PLAT_X[i], Forte04Dados.PLAT_Y[i]);
			for (int k = -1; k <= 1; k += 2)
			{
				vector2 xy = c + (k * 14, k * 14);
				Sector s = level.PointInSector(xy);
				let b = Actor.Spawn("ExplosiveBarrel", (xy, s.floorplane.ZatPoint(xy)), ALLOW_REPLACE);
				if (b && !b.TestMobjLocation()) b.Destroy();
			}
		}
		pm.A_Quake(3, 35 * 6, 0, 30000, "world/quake");
		Mensagem(pm, "\cgAS PAREDES DO CORREDOR ESTAO SE ABRINDO!\c-\nAtras da mureta voce fica protegido.\nDo lado aberto, assiste de perto... por sua conta e risco.", 5);
	}

	void TickRevelando(PlayerPawn pm)
	{
		int t = level.time - tempoEstado;
		// as galerias acendem aos poucos, piscando
		int luz = min(208, t * 2);
		if (t < 140 && random(0, 9) == 0) luz /= 3;
		LuzTag(Forte04Dados.TAG_GALERIA, luz);
		bool movendo = TagMovendo(Forte04Dados.TAG_SECRETA, true) || TagMovendo(Forte04Dados.TAG_PLATAFORMA, false)
			|| TagMovendo(Forte04Dados.TAG_MURETA, false);
		if ((t >= TEMPO_MIN_REVELACAO && !movendo) || t >= TEMPO_MAX_REVELACAO)
		{
			estado = E_PRONTO;
			LuzTag(Forte04Dados.TAG_GALERIA, 208);
			LuzTag(Forte04Dados.TAG_NICHO2, 224);
			Mensagem(pm, "Galerias abertas e plataformas no alto.\n\cdO segundo interruptor esta liberado.\c-\nProteja-se atras da mureta ou assista do lado aberto.");
		}
	}

	// ----- interruptor 2: a onda -----
	void IniciarOnda(PlayerPawn pm)
	{
		estado = E_ONDA;
		tempoEstado = level.time;
		LuzTag(Forte04Dados.TAG_NICHO2, 160);
		barris.Clear();
		Actor primeiro = null;
		let it = ThinkerIterator.Create("Actor");
		Actor a;
		while (a = Actor(it.Next()))
		{
			if (!EhBarril(a) || a.health <= 0 || !NoCorredor(a)) continue;
			barris.Push(a);
			if (!primeiro || a.pos.x > primeiro.pos.x) primeiro = a;
		}
		frente = Forte04Dados.CORR_X1;
		if (primeiro)
		{
			// o primeiro barril, perto dos interruptores, explode com tudo
			frente = primeiro.pos.x + 64;
			for (int k = 0; k < 5; k++)
			{
				let f = Actor.Spawn("OndaFogo", primeiro.pos + (frandom(-90, 90), frandom(-90, 90), frandom(8, 80)));
				if (f) f.A_SetScale(3.5);
			}
			pm.A_StartSound("world/barrelx", CHAN_AUTO, CHANF_OVERLAP, 1., ATTN_NONE);
			primeiro.DamageMobj(pm, pm, 1000, 'None');
			// no corredor, perto da primeira explosão, ninguém sobrevive;
			// do lado aberto da área de controle o impacto é forte, mas dá para aguentar
			if (!NaAreaDeControle(pm) && pm.Distance2D(primeiro) < 900)
				pm.DamageMobj(null, null, 1000, 'OndaMortal', DMG_FORCED);
			else Impacto(pm, Forte04Dados.DANO_PRIMEIRA);
		}
		pm.A_Quake(6, 35 * 2, 0, 30000, "");
		Mensagem(pm, "\cgREACAO EM CADEIA!\c-", 3);
	}

	void TickOnda(PlayerPawn pm)
	{
		frente -= VELOCIDADE_ONDA;
		// barris alcançados pela frente explodem (crédito para o jogador)
		for (int i = barris.Size() - 1; i >= 0; i--)
		{
			let b = barris[i];
			if (!b || b.health <= 0) { barris.Delete(i); continue; }
			if (b.pos.x >= frente)
			{
				b.DamageMobj(pm, pm, 1000, 'None');
				barris.Delete(i);
			}
		}
		// fogo pela largura do corredor
		if (level.time % 3 == 0)
		{
			double y = frandom(Forte04Dados.CORR_Y0 + 48, Forte04Dados.CORR_Y1 - 48);
			vector2 xy = (frente + frandom(-32, 32), y);
			Sector s = level.PointInSector(xy);
			let f = Actor.Spawn("OndaFogo", (xy, s.floorplane.ZatPoint(xy) + frandom(16, 96)));
			if (f && level.time % 9 == 0) f.A_StartSound("weapons/rocklx", CHAN_AUTO, 0, 0.9, 0.5);
		}
		// inimigos no corredor e nas galerias, alcançados pela frente, morrem
		if (level.time % 4 == 0)
		{
			let it = ThinkerIterator.Create("Actor");
			Actor m;
			while (m = Actor(it.Next()))
			{
				if (!m.bIsMonster || !m.bCountKill || m.health <= 0 || m.bFriendly) continue;
				if (!NoCorredor(m) || m.pos.x < frente) continue;
				m.DamageMobj(pm, pm, 10000, 'OndaMortal', DMG_FORCED);
			}
		}
		// o jogador fora do abrigo, alcançado pela onda, morre
		if (frente > Forte04Dados.CORR_X1 - 1200 && level.time % 18 == 0) Impacto(pm, Forte04Dados.DANO_ONDA);
		if (!NaAreaDeControle(pm) && NoCorredor(pm) && pm.pos.x >= frente - 64 && pm.health > 0)
			pm.DamageMobj(null, null, 1000, 'OndaMortal', DMG_FORCED);
		// tremor: forte perto da frente, fraco longe
		if (level.time % 18 == 0)
		{
			double d = abs(pm.pos.x - frente);
			int forca = clamp(int(7 - d / 900), 1, 7);
			pm.A_Quake(forca, 24, 0, 30000, "");
		}
		if (frente < Forte04Dados.CORR_X0 - 64)
		{
			estado = E_FIM_ONDA;
			tempoEstado = level.time;
		}
	}

	// ----- depois da onda: terceiro interruptor, corredor livre, poucos imps -----
	void Liberar(PlayerPawn pm, bool comMensagem = true)
	{
		estado = E_LIBERADO;
		hordasBloqueadas = true;
		// barris que sobraram (por exemplo, quando foram detonados a tiro) saem do caminho
		let it = ThinkerIterator.Create("Actor");
		Actor a;
		while (a = Actor(it.Next()))
		{
			if (a.health <= 0 || !NoCorredor(a)) continue;
			if (EhBarril(a)) a.Destroy();
			// quem sobrou no corredor (por exemplo, quando os barris foram detonados a tiro) morre
			else if (a.bIsMonster && a.bCountKill && !a.bFriendly) a.DamageMobj(pm, pm, 10000, 'OndaMortal', DMG_FORCED);
		}
		level.ExecuteSpecial(20, pm, null, false, Forte04Dados.TAG_PLATAFORMA, 16, Forte04Dados.ALTURA_PLATAFORMA); // Floor_LowerByValue
		level.ExecuteSpecial(20, pm, null, false, Forte04Dados.TAG_MURETA, 16, Forte04Dados.ALTURA_MURETA);
		// a porta azul fecha: quem ficou no labirinto não volta ao corredor
		level.ExecuteSpecial(10, pm, null, false, Forte04Dados.TAG_PORTA_A, 64);       // Door_Close
		impsPendentes = true;
		LuzTag(Forte04Dados.TAG_NICHO3, 224);
		if (comMensagem) Mensagem(pm, "A onda chegou ao inicio do corredor.\n\cdO terceiro interruptor esta liberado.", 5);
	}

	// os 10 imps da corrida final; na fúria ninguém novo surge, então esperam ela passar
	void SoltarImps(PlayerPawn pm)
	{
		let fc = FuriaControle(pm.FindInventory("FuriaControle"));
		if (fc && fc.emFuria) return;
		impsPendentes = false;
		for (int i = 0; i < Forte04Dados.IMP_X.Size(); i++)
		{
			vector2 xy = (Forte04Dados.IMP_X[i], Forte04Dados.IMP_Y[i]);
			Sector s = level.PointInSector(xy);
			let m = Actor.Spawn("DoomImp", (xy, s.floorplane.ZatPoint(xy)), ALLOW_REPLACE);
			if (m && !m.TestMobjLocation()) { m.ClearCounters(); m.Destroy(); }
		}
	}

	// ----- emboscadas do labirinto -----
	void TickEmboscadas(PlayerPawn pm)
	{
		bool temChave = pm.CountInv("BlueCard") > 0;
		if (temChave && !avisouChave)
		{
			avisouChave = true;
			Mensagem(pm, "\cnEMBOSCADA!\c- Volte ao inicio do estagio\ne abra a porta azul.", 4);
		}
		for (int i = 0; i < emboscadaAberta.Size(); i++)
		{
			if (emboscadaAberta[i]) continue;
			bool abrir;
			if (Forte04Dados.EMB_CHAVE[i]) abrir = temChave;
			else abrir = (pm.pos.xy - (Forte04Dados.EMB_X[i], Forte04Dados.EMB_Y[i])).Length() < 200;
			if (!abrir) continue;
			emboscadaAberta[i] = true;
			level.ExecuteSpecial(11, pm, null, false, Forte04Dados.EMB_TAG[i], 48);       // Door_Open rápido
		}
	}

	override void WorldTick()
	{
		if (!ativo) return;
		let pm = Jogador();
		if (!pm) return;
		if (level.time % 5 == 0) TickEmboscadas(pm);
		if (impsPendentes) SoltarImps(pm);
		switch (estado)
		{
		case E_REVELANDO: TickRevelando(pm); break;
		case E_ONDA:      TickOnda(pm); break;
		case E_FIM_ONDA:
			if (level.time - tempoEstado > 35 * 2) Liberar(pm);
			break;
		}
	}
}
