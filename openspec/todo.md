# Todo

Stav k 2026-12-17 večer. Podrobnosti jsou v `tasks.md` uvedené změny.

## Zítra ráno (18. 12.)

- [x] **Replika po resetu limitu B2** (hotovo 18. 12.) (fit-replica-in-b2-free-tier 3.2): v logu Litestreamu
  `txid.replica` = `txid.db`, první hodinové slučování, mazání nahromaděných souborů, žádné
  „Transaction cap“; `check-replica.sh` v 05:17 UTC hlásí ok a Telegram pošle „UP“.
  Spustí se slovy „zkontroluj repliku“.
- [x] **První noční aktualizace Dockeru** (hotovo 18. 12.) (keep-production-patched 5.6): log unattended-upgrades
  ze 02:00 UTC, verze Dockeru, kontejnery běží, restart jen pokud byl potřeba.

## Owner

- [x] **Zrušit starý Anthropic klíč** (Revoke v Console) — hotovo 18. 12. Nový klíč ve workspace běží od
  17. 12., ověřeno živým voláním.
- [x] **Kontrola disku** (keep-production-patched 5.4, hotovo 18. 12.): na healthchecks.io založit kontrolu
  „disk“ (perioda 1 den, tolerance 2 h, Telegram), URL zapsat do `deploy/.env` na serveru
  (`DISK_HEARTBEAT_URL`) a do správce hesel. Pak Claude nainstaluje cron a skript jednou spustí.
- [x] **Počet výpisů v B2** (hotovo 19. 12.: 65 do 11:40 UTC, tedy ~135 za den) (fit-replica 3.3): den po 3.2 se podívat do B2 Caps & Alerts,
  Class C za ten den má být hluboko pod 2 500.
- [x] **E-mail o selhání auditu** (hotovo 18. 12., dorazil 17. 12. ve 21:47): potvrdit, že od GitHubu přišel mail o červeném běhu
  Weekly dependency audit (keep-production-patched 6.1).

## Další dny

- [x] **Restore drill z produkční repliky** (fit-replica 3.4) — hotovo 18. 12. na serveru,
  kopie shodná s živou databází.
- [ ] **Skryté verze v bucketu** (fit-replica 3.5): starší soubory než 28 dní už Litestream
  nevidí (ověřeno 18. 12.); zbývá v B2 konzoli zapnout „show file versions“ a zkontrolovat, že
  nezůstaly skryté verze smazaných souborů (zároveň uzavírá add-deployment 3.1).
- [x] **Smazat osiřelé složky `0002` a `0003` v bucketu** (fit-replica 3.7, hotovo 18. 12.): po změně
  konfigurace je už nic nemaže a drží data starší než 28 dní. Potom znovu obnova do dočasné
  složky a porovnání s živou databází.
- [x] **Snapshot úrovně 9** (hotovo 19. 12., prošel v 00:00:03 UTC): 18. 12. v 00:00 jednou selhal („invalid argument“) přesně v okamžiku
  resetu limitu, po restartu ve 02:00 prošel. Ověřit, že další denní snapshot (~02:00 UTC) projde.
- [x] **Uzavřít keep-production-patched 5.5** (hotovo 19. 12.) (fit-replica 3.6): jediné nesplněné kritérium
  restartu byl Litestream.
- [ ] Po dokončení obou změn je archivovat.

## Z add-deployment (archivováno 19. 12.)

- [x] 5.2 Uptime monitor na `/api/health` (hotovo 19. 12., UptimeRobot) (UptimeRobot nebo Better Stack → Telegram).
- [x] 5.2 Kontrola zátěže (hotovo 19. 12.): na healthchecks.io kontrola „load“ (perioda 15 min, tolerance 30 min,
  Telegram), URL do `deploy/.env` jako `LOAD_HEARTBEAT_URL`; pak Claude `git pull` a cron
  `*/15` s `check-load.sh`. Hetzner konzole upozornění na CPU nemá.
- [x] 5.3 Kalendářní pravidlo (hotovo 19. 12.: README › Deploy windows, `deploy/upcoming-openings.sh`).
- [ ] DMARC na `quarantine`, až bude služba, která čte reporty (`_dmarc` zatím nemá `rua=`).

## Čtvrtletní aktualizace (první týden ledna, v kalendáři)

- [ ] Plná aktualizace knihoven; major verze každá zvlášť.
- [ ] Vývojové nástroje: vite 6 → 7+, vitest 2 → 5 (kritický nález platí jen pro dev server
  vystavený do sítě, náš poslouchá na localhostu).

## Odloženo: app config (zapínání funkcí za běhu)

Rozhodnuto 27. 12.: zatím nestavět. První funkce, která to potřebuje, je Floor, a té stačí seznam
vlastníků v `.env` podle vzoru `house_font_owners`.

- [ ] **Floor jen pro vybrané vlastníky**: při srovnání větve `floor` s `main` přidat
  `HEMA_SQUIRE_FLOOR_OWNERS` a jedno rozhodovací místo, např. `floor_available(tournament)`.
  Ptá se na vlastníka turnaje, ne na toho, kdo se dívá: obrazovku pistu a veřejné stránky
  používají lidé bez účtu. Mimo seznam 404 a žádný odkaz v UI. Až se Floor otevře všem, kontrola
  se smaže.
- [ ] **App config**, až nastane aspoň jedno:
  - běží dvě až tři takové funkce zároveň,
  - je potřeba přepínat bez restartu (během turnaje, kolem otevření registrací),
  - přepínat má někdo bez přístupu na server.

Návrh, ke kterému se vrátit:

- Zdroj pravdy je jeden JSON v DB, formulář nad ním jen upravuje jeho text. Schéma, defaulty a
  popisy jsou v kódu; chybějící klíč znamená default, neznámý klíč se zachová a nic neshodí.
- Stavy `off / testers / everyone`. `testers` je seznam e-mailů v tomtéž JSONu, Owner je v něm
  vždy. Nejmenuje se `admin`, protože role Admin znamená něco jiného.
- Funkce účtu se ptá na toho, kdo se dívá, funkce turnaje na vlastníka turnaje. Procesy na pozadí
  mají obyčejný typovaný parametr. Vynucuje backend, frontend jen skrývá.
- Tab v `/admin`, měnit smí jen Owner, ukládá se historie změn. Tajemství zůstávají v `.env`.
- Běhová a chybová konzole jsou samostatné změny.
