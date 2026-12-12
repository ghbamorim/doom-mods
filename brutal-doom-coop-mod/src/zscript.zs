version "4.10"

// =============================================================
//  Coop Finder - localize seus aliados no coop (Brutal Doom / GZDoom)
//
//  Teclas (configuraveis em Opcoes > Controles > "Coop Finder"):
//    coopfind_locate   - mostra todos os aliados por 6 segundos
//    coopfind_ping     - mostra VOCE para todos os aliados por 5 s
//    coopfind_respawn  - (morto) renasce perto do aliado vivo mais proximo
//
//  Chaves compartilhadas: quando um jogador pega uma chave, todos recebem;
//  quem morre e renasce recebe as chaves de volta (cvar coopfind_sharekeys).
//
//  Todos os comandos chegam via netevent (NetworkProcess), executados
//  igualmente em todas as maquinas, entao a partida nao dessincroniza.
//  Tudo que e desenho fica no RenderOverlay (escopo ui, nao altera o jogo).
//
//  Todos os nomes usam o prefixo CoopFinder / coopfind_ para nao colidir
//  com o Brutal Doom (que e DECORATE + ACS e nao define event handlers).
// =============================================================

class CoopFinderHandler : EventHandler
{
	const REVEAL_TICS = 35 * 6;
	const PING_TICS   = 35 * 5;
	const UNITS_PER_METER = 32.0;

	int revealUntil[MAXPLAYERS];
	int pingUntil[MAXPLAYERS];
	bool wantNearRespawn[MAXPLAYERS];   // pediu para renascer perto de um aliado
	Vector3 deathPos[MAXPLAYERS];       // onde o jogador morreu
	bool hasDeathPos[MAXPLAYERS];
	int respawnMsgUntil[MAXPLAYERS];    // aviso "renasceu perto de ..."
	int respawnMsgAlly[MAXPLAYERS];     // -1 = falhou
	Array<Class<Inventory> > sharedKeys; // chaves ja encontradas neste mapa

	override void OnRegister()
	{
		for (int i = 0; i < MAXPLAYERS; i++) respawnMsgAlly[i] = -1;
	}

	// =========================================================
	//  Rede
	// =========================================================
	override void NetworkProcess(ConsoleEvent e)
	{
		int p = e.Player;
		if (p < 0 || p >= MAXPLAYERS || !playeringame[p]) return;

		if (e.Name ~== "coopfind_locate")
		{
			revealUntil[p] = level.maptime + REVEAL_TICS;
			if (p == consoleplayer)
				S_StartSound("coopfind/scan", CHAN_AUTO, CHANF_UI, 0.8, ATTN_NONE);
		}
		else if (e.Name ~== "coopfind_ping")
		{
			pingUntil[p] = level.maptime + PING_TICS;
			S_StartSound("coopfind/ping", CHAN_AUTO, CHANF_UI, 1.0, ATTN_NONE);
		}
		else if (e.Name ~== "coopfind_respawn")
		{
			if (!RespawnNearAllowed()) return;
			PlayerInfo pl = players[p];
			if (pl.playerstate != PST_DEAD || !pl.mo) return;
			if (FindNearestAlly(p) < 0) return;  // ninguem vivo para ir junto

			// Mesmo efeito de apertar "Usar" morto: o motor faz o respawn
			// normal no proximo tic e PlayerRespawned move o jogador.
			wantNearRespawn[p] = true;
			pl.playerstate = PST_REBORN;
		}
	}

	// =========================================================
	//  Chaves compartilhadas
	//  Roda em escopo play, na mesma ordem em todas as maquinas
	//  (jogadores por indice, inventario na ordem da lista), entao
	//  nao dessincroniza.
	// =========================================================
	override void WorldTick()
	{
		if (level.maptime % 5 == 0) ShareKeys();
	}

	clearscope bool KeySharingOn()
	{
		if (!multiplayer || deathmatch) return false;
		CVar cv = CVar.FindCVar("coopfind_sharekeys");
		return !cv || cv.GetBool();
	}

	bool IsSharedKey(Class<Inventory> cls)
	{
		for (int k = 0; k < sharedKeys.Size(); k++)
			if (sharedKeys[k] == cls) return true;
		return false;
	}

	// Nome em portugues (sem acentos: a fonte da HUD nao tem todos)
	clearscope String KeyName(Inventory it)
	{
		if (it is "BlueCard")    return "chave azul";
		if (it is "YellowCard")  return "chave amarela";
		if (it is "RedCard")     return "chave vermelha";
		if (it is "BlueSkull")   return "caveira azul";
		if (it is "YellowSkull") return "caveira amarela";
		if (it is "RedSkull")    return "caveira vermelha";
		return "chave " .. it.GetTag();
	}

	void ShareKeys()
	{
		if (!KeySharingOn()) return;

		// 1) Registra toda chave que algum jogador tenha (vivo ou o corpo
		//    de quem acabou de morrer). Fica registrada ate o fim do mapa.
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (!playeringame[i] || !players[i].mo) continue;
			for (Inventory it = players[i].mo.Inv; it; it = it.Inv)
			{
				if (!it.bIsKeyItem) continue;
				Class<Inventory> cls = it.GetClass();
				if (IsSharedKey(cls)) continue;
				sharedKeys.Push(cls);
				Console.Printf("\cd%s pegou a %s (vale para todos)",
				               players[i].GetUserName(), KeyName(it));
			}
		}

		// 2) Entrega a quem esta vivo e ainda nao tem (inclui quem renasceu)
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (!playeringame[i] || players[i].playerstate != PST_LIVE) continue;
			Actor mo = players[i].mo;
			if (!mo || mo.health <= 0) continue;
			for (int k = 0; k < sharedKeys.Size(); k++)
				if (!mo.FindInventory(sharedKeys[k]))
					mo.GiveInventoryType(sharedKeys[k]);
		}
	}

	// =========================================================
	//  Morte / respawn
	// =========================================================
	override void PlayerDied(PlayerEvent e)
	{
		int p = e.PlayerNumber;
		if (p < 0 || p >= MAXPLAYERS || !players[p].mo) return;
		deathPos[p] = players[p].mo.Pos;
		hasDeathPos[p] = true;
		wantNearRespawn[p] = false;
	}

	override void PlayerRespawned(PlayerEvent e)
	{
		int p = e.PlayerNumber;
		if (p < 0 || p >= MAXPLAYERS) return;

		// Devolve as chaves na hora (sem esperar o proximo WorldTick)
		ShareKeys();

		bool want = wantNearRespawn[p];
		wantNearRespawn[p] = false;

		// Opcao do proprio jogador: "Usar" tambem renasce perto do aliado
		if (!want)
		{
			CVar cv = CVar.GetCVar("coopfind_respawnnear", players[p]);
			want = cv && cv.GetBool();
		}
		if (!want || !RespawnNearAllowed()) return;

		int ally = FindNearestAlly(p);
		bool ok = ally >= 0 && TeleportNear(players[p].mo, players[ally].mo);

		respawnMsgUntil[p] = level.maptime + 35 * 3;
		respawnMsgAlly[p] = ok ? ally : -1;
	}

	// Procura um ponto livre ao redor do aliado (atras dele primeiro).
	bool TeleportNear(Actor mo, Actor ally)
	{
		if (!mo || !ally) return false;

		static const double angs[] = { 180, 135, 225, 90, 270, 45, 315, 0 };
		static const double dists[] = { 64, 96, 48, 128 };

		Vector3 oldPos = mo.Pos;
		double oldAngle = mo.Angle;

		for (int d = 0; d < dists.Size(); d++)
		{
			for (int k = 0; k < angs.Size(); k++)
			{
				double ang = ally.Angle + angs[k];
				double dist = dists[d];

				// Caminho livre entre o aliado e o ponto (nao atravessar paredes)
				if (ally.LineTrace(ang, dist + mo.Radius + 4, 0,
				                   TRF_THRUACTORS | TRF_BLOCKSELF, ally.Height * 0.5))
					continue;

				Vector3 dest = ally.Vec3Angle(dist, ang);
				mo.SetOrigin(dest, false);
				mo.SetZ(mo.floorz);

				bool good = abs(mo.floorz - ally.floorz) <= 40
				         && mo.ceilingz - mo.floorz >= mo.Height
				         && mo.TestMobjLocation()
				         && mo.CheckSight(ally, SF_IGNOREVISIBILITY | SF_IGNOREWATERBOUNDARY);
				if (!good) continue;

				mo.Angle = ally.Angle;
				mo.Vel = (0, 0, 0);
				mo.ClearInterpolation();
				mo.SpawnTeleportFog(mo.Pos, false, true);
				mo.A_StartSound("coopfind/spawn", CHAN_AUTO, CHANF_DEFAULT, 1.0, ATTN_NORM);
				return true;
			}
		}

		mo.SetOrigin(oldPos, false);
		mo.Angle = oldAngle;
		return false;
	}

	// =========================================================
	//  Utilidades (usadas pelo jogo e pela tela)
	// =========================================================
	clearscope bool RespawnNearAllowed()
	{
		if (!multiplayer || deathmatch) return false;
		CVar cv = CVar.FindCVar("coopfind_allowrespawn");
		return !cv || cv.GetBool();
	}

	clearscope bool IsAlive(int i)
	{
		return playeringame[i] && players[i].mo
		    && players[i].playerstate == PST_LIVE && players[i].mo.health > 0;
	}

	// Aliado vivo mais proximo de onde o jogador morreu (ou de onde esta)
	clearscope int FindNearestAlly(int p)
	{
		Vector3 from;
		if (hasDeathPos[p]) from = deathPos[p];
		else if (players[p].mo) from = players[p].mo.Pos;

		int best = -1;
		double bestDist = 0;
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (i == p || !IsAlive(i)) continue;
			double dd = level.Vec3Diff(from, players[i].mo.Pos).Length();
			if (best < 0 || dd < bestDist) { best = i; bestDist = dd; }
		}
		return best;
	}

	clearscope double FadeAlpha(int left)
	{
		return clamp(left / 35.0, 0.0, 1.0);
	}

	clearscope int CountAllies(int me)
	{
		int n = 0;
		for (int i = 0; i < MAXPLAYERS; i++)
			if (i != me && playeringame[i]) n++;
		return n;
	}

	// =========================================================
	//  Desenho na tela
	// =========================================================
	override void RenderOverlay(RenderEvent e)
	{
		int me = consoleplayer;
		int now = level.maptime;
		int sw = Screen.GetWidth();
		int sh = Screen.GetHeight();

		double userScale = 1.0;
		CVar cs = CVar.GetCVar("coopfind_scale", players[me]);
		if (cs) userScale = clamp(cs.GetFloat(), 0.5, 3.0);
		double scale = max(1.0, sh / 400.0) * userScale;

		double lineH = smallfont.GetHeight() * scale + 6 * scale;
		double msgY = 8 * scale;
		bool revealing = revealUntil[me] > now;

		// ---- Avisos no topo ----
		if (revealing)
		{
			int secs = (revealUntil[me] - now + 34) / 35;
			String msg;
			if (CountAllies(me) > 0)
				msg = String.Format("Localizando aliados... %ds", secs);
			else
				msg = "Nenhum aliado no jogo";
			DrawLabel(msg, Font.CR_WHITE, sw * 0.5, msgY, scale, 1.0);
			msgY += lineH;
		}

		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (!playeringame[i] || pingUntil[i] <= now) continue;
			String who;
			if (i == me)
				who = "Você chamou os aliados!";
			else
				who = String.Format("%s está chamando!", players[i].GetUserName());
			double a = FadeAlpha(pingUntil[i] - now);
			if (i != me && (now / 6) % 2) a *= 0.55;  // pisca
			DrawLabel(who, Font.CR_GOLD, sw * 0.5, msgY, scale * 1.25, a);
			msgY += lineH * 1.25;
		}

		if (respawnMsgUntil[me] > now)
		{
			int ally = respawnMsgAlly[me];
			String msg;
			if (ally >= 0 && playeringame[ally])
				msg = String.Format("Você renasceu perto de %s", players[ally].GetUserName());
			else
				msg = "Sem lugar livre perto dos aliados: renasceu na largada";
			DrawLabel(msg, Font.CR_GREEN, sw * 0.5, msgY, scale, FadeAlpha(respawnMsgUntil[me] - now));
			msgY += lineH;
		}

		DrawDeathHint(me, sw, sh, scale);

		if (automapactive) return;

		// ---- Area da visao 3D (a barra de status do Brutal Doom encolhe a visao) ----
		int vx, vy, vw, vh;
		[vx, vy, vw, vh] = Screen.GetViewWindow();
		if (vw <= 0 || vh <= 0) { vx = 0; vy = 0; vw = sw; vh = sh; }

		// Modo de depuracao (so para testar a projecao sozinho): monstros viram alvos
		CVar dbg = CVar.FindCVar("coopfind_debugmonsters");
		if (revealing && dbg && dbg.GetBool())
		{
			let it = ThinkerIterator.Create("Actor");
			Actor m;
			int n = 0;
			while ((m = Actor(it.Next())) && n < 16)
			{
				if (!m.bIsMonster || m.health <= 0) continue;
				n++;
				DrawMarker(e, m, m.GetTag(), false, Color(255, 255, 80, 80), Font.CR_RED,
				           false, FadeAlpha(revealUntil[me] - now), scale, vx, vy, vw, vh);
			}
		}

		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (i == me || !playeringame[i]) continue;
			Actor mo = players[i].mo;
			if (!mo) continue;

			bool pinging = pingUntil[i] > now;
			if (!revealing && !pinging) continue;

			int left = 0;
			if (revealing) left = revealUntil[me] - now;
			if (pinging) left = max(left, pingUntil[i] - now);

			bool dead = players[i].playerstate != PST_LIVE || mo.health <= 0;
			String name = players[i].GetUserName();
			DrawMarker(e, mo, name, dead, PlayerLineColor(i), PlayerTextColor(i),
			           pinging, FadeAlpha(left), scale, vx, vy, vw, vh);
		}

	}

	// Dica na tela quando o jogador esta morto
	ui void DrawDeathHint(int me, int sw, int sh, double scale)
	{
		if (players[me].playerstate != PST_DEAD || !RespawnNearAllowed()) return;

		int ally = FindNearestAlly(me);
		String msg;
		if (ally >= 0)
		{
			String keys = KeyNames("coopfind_respawn");
			if (keys.Length() == 0) keys = "(sem tecla)";
			msg = String.Format("%s: renascer perto de %s", keys, players[ally].GetUserName());
		}
		else
			msg = "Nenhum aliado vivo para renascer perto";

		double y = sh * 0.62;
		DrawLabel(msg, Font.CR_GREEN, sw * 0.5, y, scale, 1.0);

		String useKeys = KeyNames("+use");
		if (useKeys.Length() > 0)
		{
			CVar cv = CVar.GetCVar("coopfind_respawnnear", players[me]);
			bool near = cv && cv.GetBool() && ally >= 0;
			String m2 = String.Format("%s: renascer %s", useKeys, near ? "perto do aliado" : "na largada");
			DrawLabel(m2, Font.CR_GRAY, sw * 0.5, y + smallfont.GetHeight() * scale + 8 * scale, scale, 0.9);
		}
	}

	ui String KeyNames(String cmd)
	{
		Array<int> keys;
		Bindings.GetAllKeysForCommand(keys, cmd);
		if (keys.Size() == 0) return "";
		return KeyBindings.NameAllKeys(keys, false);
	}

	// ---------------------------------------------------------
	//  Projeta um ator na tela e desenha marcador ou seta na borda
	// ---------------------------------------------------------
	ui void DrawMarker(RenderEvent e, Actor mo, String name, bool dead, Color lineColor,
	                   int textColor, bool pinging, double alpha, double scale,
	                   int vx, int vy, int vw, int vh)
	{
		int sw = Screen.GetWidth();
		int sh = Screen.GetHeight();
		double cx = vx + vw * 0.5;
		double cy = vy + vh * 0.5;
		double margin = 28 * scale;

		// Posicao interpolada, na altura do peito
		Vector3 pos = mo.Prev + level.Vec3Diff(mo.Prev, mo.Pos) * e.FracTic;
		pos.z += mo.Height * 0.6;

		Vector3 d = level.Vec3Diff(e.ViewPos, pos);
		double dist = d.Length();

		// Espaco da camera (mesma matriz do renderizador de hardware:
		// escala vertical pixelstretch antes da rotacao de pitch)
		double ca = cos(e.ViewAngle);
		double sa = sin(e.ViewAngle);
		double fwd = d.x * ca + d.y * sa;
		double rgt = d.x * sa - d.y * ca;
		double up  = d.z * level.pixelstretch;
		double cp = cos(e.ViewPitch);
		double sp = sin(e.ViewPitch);
		double f2 = fwd * cp - up * sp;
		double u2 = up * cp + fwd * sp;

		// FOV do GZDoom: horizontal para uma area 4:3; em telas largas o
		// FOV vertical fica fixo e a imagem se estende para os lados.
		double fov = 90;
		if (e.Camera && e.Camera.player) fov = e.Camera.player.FOV;
		else if (e.Camera) fov = e.Camera.CameraFOV;
		if (fov < 1) fov = 90;
		double ratio = sw / double(max(1, sh));
		double fovratio = min(ratio, 4.0 / 3.0);
		double tanHalfV = tan(fov * 0.5) / fovratio;
		double focalY = (vh * 0.5) / tanHalfV;
		double focalX = (vw * 0.5) / (tanHalfV * (vw / double(vh)));
		// (focalX == focalY: o hardware usa a proporcao da propria janela)

		double sx = 0, sy = 0;
		bool onScreen = false;
		if (f2 > 4)
		{
			sx = cx + rgt / f2 * focalX;
			sy = cy - u2 / f2 * focalY;
			onScreen = sx >= vx + margin && sx <= vx + vw - margin
			        && sy >= vy + margin && sy <= vy + vh - margin;
		}

		Color lc = dead ? Color(255, 140, 140, 140) : lineColor;
		int tc = dead ? Font.CR_GRAY : textColor;

		// Quem esta chamando pisca
		if (pinging && (level.maptime / 5) % 2) alpha *= 0.3;
		int a = int(255 * alpha);

		String label = String.Format("%s  %dm", name, int(dist / UNITS_PER_METER));
		if (dead) label = label .. " (morto)";

		double pulse = 1.0;
		if (pinging) pulse = 1.0 + 0.35 * sin((level.maptime + e.FracTic) * 20.0);
		double th = 2.0 * scale;

		Screen.SetClipRect(vx, vy, vw, vh);

		if (onScreen)
		{
			double r = 9 * scale * pulse;
			DrawDiamond(sx, sy, r, th, lc, a);
			DrawDiamond(sx, sy, r * 0.45, th, lc, a);
			DrawLabel(label, tc, sx, sy - r - smallfont.GetHeight() * scale - 6 * scale, scale, alpha);
			Screen.ClearClipRect();
			return;
		}

		// ----- Fora da tela: seta na borda apontando o aliado -----
		double dx, dy;
		if (f2 > 4)
		{
			dx = sx - cx;
			dy = sy - cy;
		}
		else
		{
			// Atras de voce: a seta vai para a parte de baixo da tela,
			// inclinada para o lado em que o aliado esta
			dx = rgt;
			dy = max(-f2, 1.0);
		}
		double len = sqrt(dx * dx + dy * dy);
		if (len < 0.0001) { dx = 0; dy = 1; len = 1; }
		double ux = dx / len;
		double uy = dy / len;

		double hw = vw * 0.5 - margin;
		double hh = vh * 0.5 - margin;
		double tx = abs(ux) > 0.0001 ? hw / abs(ux) : 1e9;
		double ty = abs(uy) > 0.0001 ? hh / abs(uy) : 1e9;
		double t = min(tx, ty);
		double px = cx + ux * t;
		double py = cy + uy * t;

		DrawArrow(px, py, ux, uy, 16 * scale * pulse, th, lc, a);

		// Texto para dentro da tela, sem cobrir a seta
		double off = 24 * scale;
		double lw = smallfont.StringWidth(label) * scale;
		DrawLabel(label, tc, px - ux * (off + lw * 0.5),
		          py - uy * off - smallfont.GetHeight() * scale * 0.5, scale, alpha);
		Screen.ClearClipRect();
	}

	// ---------------------------------------------------------
	ui void DrawDiamond(double x, double y, double r, double th, Color c, int a)
	{
		Screen.DrawThickLine(x, y - r, x + r, y, th, c, a);
		Screen.DrawThickLine(x + r, y, x, y + r, th, c, a);
		Screen.DrawThickLine(x, y + r, x - r, y, th, c, a);
		Screen.DrawThickLine(x - r, y, x, y - r, th, c, a);
	}

	ui void DrawArrow(double px, double py, double ux, double uy, double size,
	                  double th, Color c, int a)
	{
		double bx = px - ux * size;
		double by = py - uy * size;
		double nx = -uy;
		double ny = ux;
		double w = size * 0.6;

		for (int k = -6; k <= 6; k++)
		{
			double f = k / 6.0;
			Screen.DrawThickLine(px, py, bx + nx * w * f, by + ny * w * f, th, c, a);
		}
	}

	ui void DrawLabel(String txt, int fontColor, double x, double y, double scale, double alpha)
	{
		if (alpha <= 0) return;
		Font fnt = smallfont;
		double w = fnt.StringWidth(txt) * scale;
		double h = fnt.GetHeight() * scale;
		int sw = Screen.GetWidth();
		int sh = Screen.GetHeight();
		x = clamp(x - w * 0.5, 4.0, sw - w - 4.0);
		y = clamp(y, 4.0, sh - h - 4.0);

		Screen.Dim(Color(0, 0, 0), 0.55 * alpha,
		           int(x - 3 * scale), int(y - 2 * scale), int(w + 6 * scale), int(h + 4 * scale));
		Screen.DrawText(fnt, fontColor, x, y, txt,
		                DTA_ScaleX, scale, DTA_ScaleY, scale, DTA_Alpha, alpha);
	}

	// ---------------------------------------------------------
	clearscope Color PlayerLineColor(int i)
	{
		switch (i % 8)
		{
			case 0:  return Color(255,  80, 255,  80);  // verde
			case 1:  return Color(255, 255, 220,  60);  // amarelo
			case 2:  return Color(255,  80, 180, 255);  // azul
			case 3:  return Color(255, 255,  90,  90);  // vermelho
			case 4:  return Color(255, 255, 140,  40);  // laranja
			case 5:  return Color(255, 200, 100, 255);  // roxo
			case 6:  return Color(255,  80, 255, 255);  // ciano
			default: return Color(255, 255, 255, 255);  // branco
		}
	}

	clearscope int PlayerTextColor(int i)
	{
		switch (i % 8)
		{
			case 0:  return Font.CR_GREEN;
			case 1:  return Font.CR_YELLOW;
			case 2:  return Font.CR_LIGHTBLUE;
			case 3:  return Font.CR_RED;
			case 4:  return Font.CR_ORANGE;
			case 5:  return Font.CR_PURPLE;
			case 6:  return Font.CR_CYAN;
			default: return Font.CR_WHITE;
		}
	}
}
