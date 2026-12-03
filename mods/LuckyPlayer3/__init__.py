# Lucky Player 3 - Borderlands 3
# - Cada jefe suelta su legendaria propia (o una legendaria al azar si no tiene), junto al jugador.
# - Velocidad y salto multiplicados (ajustables).
# - Experiencia de misiones y general multiplicada (ajustable).
# - Fabricante eridiano: modo alternativo = 5 legendarias por 50 de eridio (estándar morado, legendario naranja).
# - Mochila +200 espacios y recogida automática de equipo a menos de 3 m (viene apagada).
# - Botones para añadir llaves doradas, llaves de diamante y eridio.
# MIT License (c) 2026 Angel - ver LICENSE
import time
from pathlib import Path
from typing import Any

import unrealsdk
from unrealsdk.unreal import WeakPointer
from mods_base import BoolOption, build_mod, ButtonOption, hook, SliderOption
from unrealsdk.hooks import Type

AQUI = Path(__file__).parent
REGISTRO = AQUI / "registro.txt"
PERSONAL = (AQUI / "personal.txt").exists()   # la versión personal trae límites más altos
try:
    from .idioma import IDIOMA   # el paquete en inglés trae idioma.py con IDIOMA = "en"
except ImportError:
    IDIOMA = "es"


def T(es: str, en: str) -> str:
    return en if IDIOMA == "en" else es

if PERSONAL:
    L = dict(vel=(6.0, 1.0, 6.0), salto=(6.0, 1.0, 6.0), xpm=(10.0, 0.1, 10.0), xpg=(100, 1, 100))
else:
    L = dict(vel=(2.0, 1.0, 3.0), salto=(3.0, 1.0, 3.0), xpm=(5.0, 0.1, 5.0), xpg=(1, 1, 10))

op_vel = SliderOption(T("Multiplicador de velocidad", "Speed multiplier"), L["vel"][0], L["vel"][1], L["vel"][2], 0.5, is_integer=False)
op_salto = SliderOption(T("Multiplicador de salto", "Jump multiplier"), L["salto"][0], L["salto"][1], L["salto"][2], 0.5, is_integer=False)
op_xpm = SliderOption(T("Experiencia recibida por misión", "Mission XP multiplier"), L["xpm"][0], L["xpm"][1], L["xpm"][2], 0.1, is_integer=False,
                      description=T("Multiplica la experiencia que da cada misión completada.", "Multiplies the XP from every completed mission."))
op_xpg = SliderOption(T("Multiplicador de experiencia en general", "General XP multiplier"), L["xpg"][0], L["xpg"][1], L["xpg"][2], 1,
                      description=T("Experiencia de todo lo que no sea misiones (sobre todo matar enemigos).", "XP from everything except missions (mostly killing enemies)."))
op_llaves = SliderOption(T("Llaves doradas a añadir", "Golden keys to add"), 10, 1, 100, 1,
                        description=T("Cuántas llaves doradas da el botón de abajo.", "How many golden keys the button below gives."))

BOLSA_ARMAS = "/Game/GameData/Loot/ItemPools/Guns/ItemPool_Guns_Legendary.ItemPool_Guns_Legendary"
CATEGORIAS = "/Game/Gear/_Shared/_Design/InventoryCategories/InventoryCategory_{0}.InventoryCategory_{0}"
LLAVE = CATEGORIAS.format("GoldenKey")
NO_LEGENDARIA = ("cash", "money", "health", "ammo", "eridium", "explosion", "spit", "spray", "supplies", "mission")


def log(texto: str) -> None:
    try:
        if REGISTRO.exists() and REGISTRO.stat().st_size > 2_000_000:
            REGISTRO.unlink()
        with REGISTRO.open("a", encoding="utf-8") as f:
            f.write(time.strftime("%H:%M:%S ") + texto + "\n")
    except Exception:
        pass


def _cargar(ruta: str) -> Any:
    try:
        return unrealsdk.find_object("ItemPoolData", ruta)
    except Exception:
        unrealsdk.load_package(ruta.split(".")[0])
        return unrealsdk.find_object("ItemPoolData", ruta)


# El controlador del jugador se guarda con WeakPointer: al cambiar de mapa o volver al menú el
# juego lo borra, y leer un objeto borrado CERRÓ el juego (EXCEPTION_ACCESS_VIOLATION, 2026-12-01).
_pc: list = [None]


def _jugador() -> Any:
    try:
        pc = _pc[0]() if _pc[0] is not None else None
        if pc is not None and pc.Pawn is not None:
            return pc
    except Exception:
        pass
    for pc in unrealsdk.find_all("OakPlayerController", exact=False):
        if pc.Pawn is not None and "Default__" not in pc._path_name():
            return pc
    return None


def _soltar(contexto: Any, bolsa: Any) -> list:
    lib = unrealsdk.find_object("OakBlueprintLibrary", "/Script/OakGame.Default__OakBlueprintLibrary")
    r = lib.SpawnLoot(contexto, bolsa, "None", None, [], 0.0, False)
    return list(r[1]) if isinstance(r, tuple) and len(r) > 1 and r[1] is not None else []


# ------------------------------------------------------------------ jefes
_jefes_hechos: set[str] = set()


# Jefes de historia que el juego trata como enemigos comunes (sin lista de jefe):
# Pinchito (Shiv), del Paso del Pacto, solo suelta escopetas comunes.
JEFES_EXTRA = (
    "BPChar_PsychoBadassPrologue_C",                                  # Pinchito
    "BPChar_GiganticMech1_C", "BPChar_GiganticMech2_C",               # mechs gigantes (Wotan?)
    "BPChar_MansionBoss_C", "BPChar_PromBoss_C",
    "BPChar_Goliath_SlaughterBoss_C",
    "BPChar_Goon_TrialBoss_C", "BPChar_Guardian_TrialBoss_C", "BPChar_Mech_TrialBoss_C",   # Pruebas
    "BPChar_Saurian_TrialBoss_C", "BPChar_Skag_TrialBoss_C", "BPChar_Tink_TrialBoss_C",
    "BPChar_Saurian_SlaughterBoss_C",                                 # arenas de masacre
)


def _es_jefe(pawn: Any, balance: Any) -> bool:
    """Jefe = su lista de botín al morir es de jefe (ItemPoolList_Boss, _MiniBoss, _VaultBoss...).
    Estar en una carpeta "_Unique" NO basta: ahí también hay esbirros comunes de misión
    (ej. BPChar_PsychoInfectedOnes, que soltaban una legendaria cada uno). Esos solo cuentan si
    traen una legendaria propia en su botín."""
    try:
        listas = [l.Name.lower() for l in balance.DropOnDeathItemPools.ItemPoolLists if l]
    except Exception:
        listas = []
    if any("boss" in l for l in listas):
        return True
    if pawn.Class.Name in JEFES_EXTRA:
        return True
    return "/_unique/" in pawn.Class._path_name().lower() and bool(_bolsas_propias(balance))


def _bolsas_propias(balance: Any) -> list:
    propias = []
    try:
        for e in balance.DropOnDeathItemPools.ItemPools:
            b = e.ItemPool
            if b is None:
                continue
            ruta = b._path_name().lower()
            if any(k in ruta for k in NO_LEGENDARIA):
                continue
            if "/unique/" in ruta or "dedicated" in ruta or "_unique" in ruta or "/enemies/" in ruta:
                propias.append(b)
    except Exception:
        pass
    return propias


@hook("/Script/AIModule.AIController:OnUnpossess", Type.POST)
def _al_morir(_obj: Any, args: Any, _ret: Any, _func: Any) -> None:
    try:
        pawn = args.UnpossessedPawn
        if pawn is None or pawn._path_name() in _jefes_hechos:
            return
        dc = getattr(pawn, "DamageComponent", None)
        if dc is None or not dc.bCurrentlyDead:
            return
        balance = getattr(pawn, "BalanceComponent", None)
        if balance is None or balance.Class.Name != "AIBalanceStateComponent" or not _es_jefe(pawn, balance):
            return
        _jefes_hechos.add(pawn._path_name())
        pc = _jugador()
        if pc is None:
            return
        propias = _bolsas_propias(balance)
        bolsas = list(propias)
        # La bolsa propia de algunos jefes no es legendaria (p. ej. EnforcerSacrificeBoss suelta un arma azul):
        # si ninguna bolsa propia es legendaria, se agrega una legendaria al azar para que siempre haya una.
        if not any("legendary" in b._path_name().lower() for b in propias):
            bolsas.append(_cargar(BOLSA_ARMAS))
        soltado = []
        for b in bolsas:
            soltado += _soltar(pc.Pawn, b)
        log(f"Jefe {pawn.Class.Name}: {'propia + legendaria' if propias else 'al azar'} -> "
            f"{[b.Name for b in bolsas]} ({len(soltado)} objetos)")
    except Exception as e:
        log(f"ERROR jefe: {e!r}")


# ------------------------------------------------------------------ experiencia
# BL3 suma la experiencia por código nativo (sin pasar por funciones que se puedan interceptar),
# así que se vigila el total cada medio segundo y se añade la diferencia multiplicada.
_xp = {"ultimo": None, "mision_hasta": 0.0}


def _experiencia(pawn: Any) -> None:
    b = getattr(pawn, "BalanceComponent", None)
    if b is None or b.Class.Name != "PlayerBalanceStateComponent":
        return
    total = int(b.GetExperience())
    previo = _xp["ultimo"]
    _xp["ultimo"] = total
    if previo is None or total <= previo:
        return
    ganado = total - previo
    es_mision = time.monotonic() < _xp["mision_hasta"]
    mult = float(op_xpm.value if es_mision else op_xpg.value)
    extra = int(round(ganado * (mult - 1)))
    if extra <= 0:
        return
    b.AddExperience(extra, 2 if es_mision else 1, 0)
    _xp["ultimo"] = int(b.GetExperience())
    log(f"Experiencia ({'misión' if es_mision else 'general'}): {ganado} + {extra}")


# ------------------------------------------------------------------ velocidad y salto
_natural: dict[str, tuple] = {}
_ultimo = [0.0]


def _poner(attr: Any, base: float, valor: float, mult: float) -> None:
    # base = valor sin habilidades; valor = con habilidades/equipo (se conserva ese extra)
    if abs(attr.BaseValue - base * mult) > 0.5 or abs(attr.Value - valor * mult) > 0.5:
        attr.BaseValue = base * mult
        attr.Value = valor * mult


def _aplicar(pawn: Any, vel: float, salto: float) -> None:
    m = pawn.CharacterMovement
    # Los valores naturales se guardan por CLASE de personaje y no se borran nunca: si se volvieran a
    # leer tras un cambio de mapa o reaparición, se leerían ya multiplicados y se acumularían (fallo de BL1/BL2).
    clave = pawn.Class.Name
    if clave not in _natural:
        _natural[clave] = (m.MaxWalkSpeed.BaseValue, m.MaxWalkSpeed.Value, m.MaxSprintSpeed.BaseValue, m.MaxSprintSpeed.Value,
                           m.JumpGoal_Default.InitialZVelocity, m.JumpGoal_Default.GoalHeight,
                           m.JumpGoal_Sprinting.InitialZVelocity, m.JumpGoal_Sprinting.GoalHeight, m.JumpZVelocity)
        log(f"Valores naturales: {_natural[clave]}")
    andar, andar_v, correr, correr_v, v0, h0, vs, hs, jz = _natural[clave]
    _poner(m.MaxWalkSpeed, andar, andar_v, vel)
    _poner(m.MaxSprintSpeed, correr, correr_v, vel)
    # salto: velocidad inicial x salto (como en BL1/BL2); la altura sube con el cuadrado
    for goal, v, h in ((m.JumpGoal_Default, v0, h0), (m.JumpGoal_Sprinting, vs, hs)):
        if abs(goal.InitialZVelocity - v * salto) > 0.5:
            goal.InitialZVelocity = v * salto
            goal.GoalHeight = h * salto * salto
    if abs(m.JumpZVelocity - jz * salto) > 0.5:
        m.JumpZVelocity = jz * salto


# ------------------------------------------------------------------ Búsqueda rápida de actores
# unrealsdk.find_all recorre TODOS los objetos del juego (~30 ms cada vez) y provocaba tirones
# cada medio segundo (medido 2026-12-01). GetAllActorsOfClass solo mira los actores del mapa (~0,02 ms).
PICKUP = "/Game/Pickups/_Shared/_Design/BP_OakInventoryItemPickup.BP_OakInventoryItemPickup_C"
FABRICADOR = "/Game/Gear/Weapons/HeavyWeapons/Eridian/_Shared/_Design/BPWeap_Eridian_Fabricator.BPWeap_Eridian_Fabricator_C"
_cache: dict[str, Any] = {}


def _clase(ruta: str) -> Any:
    if ruta not in _cache:
        _cache[ruta] = unrealsdk.find_object("BlueprintGeneratedClass", ruta)
    return _cache[ruta]


def _actores(ctx: Any, ruta: str) -> list:
    if "GS" not in _cache:
        _cache["GS"] = unrealsdk.find_class("GameplayStatics").ClassDefaultObject
    try:
        return list(_cache["GS"].GetAllActorsOfClass(ctx, _clase(ruta), [])[1])
    except Exception:
        return []


def _componentes(actor: Any, clase: str) -> list:
    r = actor.GetComponentsByClass(unrealsdk.find_class(clase))
    return list(r[0] if isinstance(r, tuple) else r)


# ------------------------------------------------------------------ Mochila y recogida automática
MOCHILA_EXTRA = 200
RADIO_RECOGIDA = 300.0   # 3 m (1 unidad = 1 cm)
op_recoger = BoolOption(T("Recoger automáticamente", "Auto-pickup"), False, T("Sí", "On"), T("No", "Off"),
                        description=T("Recoge solo las armas, granadas, escudos, artefactos y mods de clase a menos de 3 m (viene apagada).",
                                      "Picks up only weapons, grenades, shields, artifacts and class mods within 3 m (off by default)."))


def _mochila(pawn: Any, extra: int) -> None:
    """+200 espacios: se suma a la base (16) para que las mejoras SDU del juego se sigan sumando encima."""
    m = pawn.InventoryList.MaxInventoryItems
    tiene = m.BaseValue >= MOCHILA_EXTRA
    if extra and not tiene:
        m.BaseValue += MOCHILA_EXTRA
        m.Value += MOCHILA_EXTRA
        log(f"Mochila: +{MOCHILA_EXTRA} espacios (ahora {int(m.Value)})")
    elif not extra and tiene:
        m.BaseValue -= MOCHILA_EXTRA
        m.Value -= MOCHILA_EXTRA


def _recoger(pawn: Any) -> None:
    if not op_recoger.value:
        return
    yo = pawn.K2_GetActorLocation()
    for p in _actores(pawn, PICKUP):
        try:
            b = p.GetInventoryBalanceStateComponent()
            if b is None or "Mission" in b.Class.Name:   # objetos de misión: no se tocan
                continue
            l = p.K2_GetActorLocation()
            if (l.X - yo.X) ** 2 + (l.Y - yo.Y) ** 2 + (l.Z - yo.Z) ** 2 > RADIO_RECOGIDA ** 2:
                continue
            p.TryMassPickupBy(pawn)
        except Exception:
            pass


@hook("/Script/Engine.Actor:ReceiveTick", Type.POST)
def _tick(obj: Any, _args: Any, _ret: Any, _func: Any) -> None:
    if "BPCont_Player" not in obj.Class.Name:
        return
    _pc[0] = WeakPointer(obj)
    ahora = time.monotonic()
    if ahora - _ultimo[0] < 0.5:
        return
    _ultimo[0] = ahora
    try:
        pawn = obj.Pawn
        if pawn is None or "BPChar_" not in pawn.Class.Name or getattr(pawn, "CharacterMovement", None) is None:
            return   # vehículos u otros: no se tocan
        _aplicar(pawn, float(op_vel.value), float(op_salto.value))
        _experiencia(pawn)
        _fabricante(pawn)
        _mochila(pawn, MOCHILA_EXTRA)
        _recoger(pawn)
    except Exception as e:
        log(f"ERROR movimiento: {e!r}")


def _restaurar() -> None:
    for pc in unrealsdk.find_all("OakPlayerController", exact=False):
        try:
            pawn = pc.Pawn
            if pawn is not None and pawn.Class.Name in _natural:
                _aplicar(pawn, 1.0, 1.0)
            if pawn is not None and getattr(pawn, "InventoryList", None) is not None:
                _mochila(pawn, 0)
        except Exception:
            pass


@hook("/Script/Engine.PlayerController:ClientRestart", Type.POST)
def _cambio_de_mapa(*_: Any) -> None:
    _jefes_hechos.clear()
    _pc[0] = None
    _xp["ultimo"] = None


# ------------------------------------------------------------------ Fabricante eridiano
# El Fabricante ya trae 2 modos (se cambia con la C): normal = 10 armas comunes por 10 de eridio,
# y uno alternativo = 1 legendaria por 250 de eridio. El mod deja el alternativo en
# 5 legendarias por 50 de eridio (solo legendarias, sin los objetos de la máquina de Earl).
FAB_COSTO, FAB_ARMAS = 50, 5
_fab = {"ultimo": 0.0, "bolsa": False}
FX = "/Game/Gear/Weapons/HeavyWeapons/Eridian/_Shared/Effects/Systems/{0}.{0}"


def _efecto(nombre: str) -> Any:
    try:
        return unrealsdk.find_object("ParticleSystem", FX.format(nombre))
    except Exception:
        unrealsdk.load_package(FX.format(nombre).split(".")[0])
        return unrealsdk.find_object("ParticleSystem", FX.format(nombre))


NARANJA = (1.0, 0.38, 0.0)   # color de las legendarias
_naranja_hecho = [False]


def _pintar_legendario() -> None:
    """Los efectos rojos del juego (que ahora usa el modo legendario) pasan a naranja legendario."""
    if _naranja_hecho[0]:
        return
    _naranja_hecho[0] = True
    n = 0
    for nombre in ("PS_Eridian_Fabricator_Charge", "PS_Eridian_Fabricator_ChargeBack", "PS_Eridian_Fabricator_MuzzleFlash",
                   "PS_Eridian_Fabricator_Charge_AltFire", "PS_Eridian_Fabricator_ChargeBack_AltFire",
                   "PS_Eridian_Fabricator_MuzzleFlash_AltFire"):
        try:
            for e in _efecto(nombre).Emitters:
                if e is None:
                    continue
                for lod in e.LODLevels:
                    for m in lod.Modules:
                        if m is None or m.Class.Name != "ParticleModuleColor":
                            continue
                        d = m.StartColor.Distribution
                        if d is None or d.Class.Name != "DistributionVectorConstant":
                            continue
                        c = d.Constant
                        if c.X > 0.5 and c.Y < 0.2 and c.Z < 0.2:   # solo lo que es rojo
                            c.X, c.Y, c.Z = NARANJA
                            n += 1
        except Exception as e:
            log(f"ERROR color naranja: {e!r}")
    log(f"Fabricante: {n} colores del modo legendario pasados a naranja")


def _colores_fabricante(pawn: Any) -> None:
    """Pedido del usuario: modo estándar morado y modo legendario naranja.
    El arma tiene 2 grupos fijos de 6 efectos (uno por modo); el juego no cambia plantillas al cambiar
    de modo ni al cargar. Ordenados por el número del nombre (ParticleSystemComponent_N, NO el orden de
    find_all): los 6 primeros = estándar -> *_AltFire (morado); los 6 siguientes = legendario -> base
    (rojo, pintado a naranja por _pintar_legendario). Confirmado en juego 2026-12-01. Idempotente."""
    for arma in _actores(pawn, FABRICADOR):
        try:
            comps = [c for c in _componentes(arma, "ParticleSystemComponent")
                     if c.Template is not None and c.Template.Name.startswith("PS_Eridian_Fabricator_")]
            if len(comps) != 12:
                continue
            comps.sort(key=lambda c: int(c.Name.rsplit("_", 1)[1]))
            for i, c in enumerate(comps):
                base = c.Template.Name.removesuffix("_AltFire")
                quiero = base + "_AltFire" if i < 6 else base
                if c.Template.Name != quiero:
                    c.SetTemplate(_efecto(quiero))
        except Exception as e:
            log(f"ERROR colores fabricante: {e!r}")


def _fabricante(pawn: Any) -> None:
    ahora = time.monotonic()
    if ahora - _fab["ultimo"] < 2.0:
        return
    _fab["ultimo"] = ahora
    armas = _actores(pawn, FABRICADOR)
    if not armas:   # jugadores sin Fabricante (p. ej. recién empezando): no se carga nada
        return
    for c in [c for a in armas for c in _componentes(a, "WeaponFireLootComponent")]:
        try:
            if c.Name != "UM1_PC":
                continue
            if (c.ShotAmmoCost.BaseValue != FAB_COSTO or c.MinShotAmmoCost != FAB_COSTO
                    or c.ProjectilesPerShot.BaseValue != FAB_ARMAS):
                c.MinShotAmmoCost = FAB_COSTO   # el juego trae un mínimo de 250 que manda sobre el costo
                c.ShotAmmoCost.BaseValue = FAB_COSTO
                c.ShotAmmoCost.Value = FAB_COSTO
                c.ProjectilesPerShot.BaseValue = FAB_ARMAS
                c.ProjectilesPerShot.Value = FAB_ARMAS
                log(f"Fabricante: modo legendario = {FAB_ARMAS} legendarias por {FAB_COSTO} de eridio")
        except Exception as e:
            log(f"ERROR fabricante: {e!r}")
    _colores_fabricante(pawn)
    _pintar_legendario()
    if not _fab["bolsa"]:
        try:
            p = _cargar("/Game/GameData/Loot/ItemPools/Fabricator/ItemPool_FabricatorGuns_AltFire.ItemPool_FabricatorGuns_AltFire")
            for it in p.BalancedItems:
                if it.ItemPoolData is not None and "Legendary" not in it.ItemPoolData.Name:
                    it.Weight.BaseValueConstant = 0.0
            p.Quantity.BaseValueConstant = 1.0
            p.Quantity.AttributeInitializer = None
            _fab["bolsa"] = True
        except Exception as e:
            log(f"ERROR bolsa fabricante: {e!r}")


# ------------------------------------------------------------------ llaves doradas
def _dar_llaves(_b: Any = None) -> None:
    pc = _jugador()
    if pc is None:
        return
    try:
        cantidad = int(op_llaves.value)
        pc.ClientAddPremiumCurrency(cantidad, unrealsdk.find_object("InventoryCategoryData", LLAVE))
        log(f"Llaves doradas añadidas: {cantidad}")
    except Exception as e:
        log(f"ERROR llaves: {e!r}")


def _dar_moneda(nombre: str, categoria: str, cantidad: int, premium: bool) -> None:
    pc = _jugador()
    if pc is None:
        return
    try:
        cat = unrealsdk.find_object("InventoryCategoryData", CATEGORIAS.format(categoria))
        if premium:
            pc.ClientAddPremiumCurrency(cantidad, cat)
        else:
            pc.ServerAddCurrency(cantidad, cat)
        log(f"{nombre} añadido: {cantidad}")
    except Exception as e:
        log(f"ERROR {nombre}: {e!r}")


op_eridio = SliderOption(T("Eridio a añadir", "Eridium to add"), 500, 10, 5000, 10,
                         description=T("Cuánto eridio da el botón de abajo.", "How much eridium the button below gives."))
op_boton_eridio = ButtonOption(T("Añadir eridio", "Add eridium"), on_press=lambda _b=None: _dar_moneda("Eridio", "Eridium", int(op_eridio.value), False),
                               description=T("Suma el eridio elegido arriba.", "Adds the eridium chosen above."))
op_diamante = SliderOption(T("Llaves de diamante a añadir", "Diamond keys to add"), 1, 1, 50, 1,
                           description=T("Cuántas llaves de diamante (la Armería de Diamante) da el botón de abajo.",
                                         "How many diamond keys (for the Diamond Armory) the button below gives."))
op_boton_diamante = ButtonOption(T("Añadir llaves de diamante", "Add diamond keys"),
                                 on_press=lambda _b=None: _dar_moneda("Llaves de diamante", "DiamondKey", int(op_diamante.value), True),
                                 description=T("Suma las llaves de diamante elegidas arriba.", "Adds the diamond keys chosen above."))

op_boton_llaves = ButtonOption(T("Añadir llaves doradas", "Add golden keys"), on_press=_dar_llaves,
                               description=T("Suma las llaves elegidas arriba (se usan en el cofre dorado de Sanctuary).",
                                             "Adds the keys chosen above (used on the golden chest in Sanctuary)."))


def _destrabar(_b: Any = None, probar: bool = False) -> str:
    """Destraba la misión seguida: 1.er toque marca lo pendiente; si no queda nada, pasa a la fase siguiente."""
    try:
        for t in unrealsdk.find_all("OakMissionTracker", exact=False):
            if t.Name.startswith("Default") or t.TrackedMission is None:
                continue
            for mi in t.MissionList:
                if mi.Status != 1 or mi.MissionClass != t.TrackedMission or mi.Mission is None:
                    continue
                s = mi.ActiveObjectiveSet
                if s is None:
                    return "sin fase activa"
                objs = list(mi.Mission.Objectives)
                prog = list(mi.ObjectivesProgress)
                act = list(s.Objectives)
                hechos = []
                for i, o in enumerate(objs):
                    if o not in act or o.bOptional or i >= len(prog):
                        continue
                    meta = max(1, o.ObjectiveCount)
                    if prog[i] < meta:
                        hechos.append(o.Name)
                        if not probar:
                            mi.Mission.UpdateObjective(o, None, meta)
                if hechos:
                    msg = f"{mi.MissionClass.Name}: marcados {hechos}"
                else:
                    sets = list(mi.Mission.ObjectiveSets)
                    k = sets.index(s) if s in sets else -1
                    if k < 0 or k + 1 >= len(sets):
                        return f"{mi.MissionClass.Name}: no hay fase siguiente"
                    if not probar:
                        mi.Mission.AdvanceObjectiveSet(sets[k + 1])
                    msg = f"{mi.MissionClass.Name}: fase {s.Name} -> {sets[k + 1].Name}"
                log("Destrabar " + ("(prueba) " if probar else "") + msg)
                return msg
        return "no hay misión seguida"
    except Exception as e:
        log(f"ERROR destrabar: {e!r}")
        return repr(e)


op_boton_destrabar = ButtonOption(T("Destrabar misión", "Unstick mission"), on_press=_destrabar,
                                  description=T("Si la misión que sigues se queda pegada (por ejemplo, tras una transmisión), "
                                                "apriétalo una vez: marca como hecho el objetivo pendiente. Si sigue pegada, "
                                                "apriétalo otra vez y pasa a la fase siguiente.",
                                                "If the mission you are tracking gets stuck (for example, after a transmission), "
                                                "press it once: it marks the pending objective as done. If it is still stuck, "
                                                "press it again to move to the next step."))

mod = build_mod(
    options=[op_vel, op_salto, op_recoger, op_boton_destrabar, op_xpm, op_xpg, op_llaves, op_boton_llaves, op_eridio, op_boton_eridio, op_diamante, op_boton_diamante],
    hooks=[_al_morir, _tick, _cambio_de_mapa],
    on_disable=_restaurar,
)
log(f"Lucky Player 3 cargado ({'personal' if PERSONAL else 'pública'})")
