"""Tests de templates/vmc.yaml et de l'automatisation « VMC Auto » dans un vrai Home Assistant."""
import os
from datetime import datetime, timedelta

import pytest
import yaml
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    async_fire_time_changed,
    async_mock_service,
)

OUT = os.environ["VMC_OUT"]
LIGHTS = [
    "switch.hotte_power_state",
    "switch.eclairage_salle_de_bains",
    "switch.eclairage_wc_haut",
    "switch.eclairage_wc_bas",
    "switch.eclairage_douche_haut",
    "switch.eclairage_douche_bas",
]
SENSOR = "binary_sensor.vmc_demande"


async def _setup(hass, freezer, hour, minute=0, temp="10", cost="0.2", on=(), automation=False):
    await hass.config.async_set_time_zone("Europe/Paris")
    t = datetime(2026, 12, 7, hour, minute, 30, tzinfo=dt_util.get_default_time_zone())
    freezer.move_to(t)
    for e in LIGHTS:
        hass.states.async_set(e, "on" if e in on else "off")
    hass.states.async_set("sensor.villeveyrac_temperature", temp)
    hass.states.async_set("sensor.energy_tempo_cost", cost)
    hass.states.async_set("fan.vmc", "off")
    tpl = yaml.safe_load(open(os.path.join(OUT, "templates/vmc.yaml")))
    assert await async_setup_component(hass, "template", {"template": tpl})
    calls = None
    if automation:
        calls = {
            "on": async_mock_service(hass, "fan", "turn_on"),
            "off": async_mock_service(hass, "fan", "turn_off"),
        }
        auto = yaml.safe_load(open(os.path.join(OUT, "vmc_automation.yaml")))
        assert await async_setup_component(hass, "automation", {"automation": auto})
    await hass.async_block_till_done()
    return t, calls


def _state(hass):
    return hass.states.get(SENSOR).state


async def _advance(hass, freezer, t, delta):
    t = t + delta
    freezer.move_to(t)
    async_fire_time_changed(hass, t)
    await hass.async_block_till_done()
    return t


# --- Table de vérité du capteur ---------------------------------------------

@pytest.mark.parametrize(
    "hour,temp,cost,on,expected",
    [
        # Pièces / hotte : une seule suffit, quelle que soit la météo (froid, 10h)
        *[(10, "10", "0.2", (e,), "on") for e in LIGHTS],
        (10, "10", "0.2", (), "off"),
        # Température douce : toute la journée, bornes 18 et 25 incluses
        (10, "20", "0.2", (), "on"),
        (10, "18", "0.2", (), "on"),
        (10, "25", "0.2", (), "on"),
        (10, "17.9", "0.2", (), "off"),
        (10, "25.1", "0.2", (), "off"),
        # Froid : 13h-15h
        (12, "10", "0.2", (), "off"),
        (13, "10", "0.2", (), "on"),
        (14, "10", "0.2", (), "on"),
        (15, "10", "0.2", (), "off"),
        # Chaud : 3h-5h
        (2, "30", "0.2", (), "off"),
        (3, "30", "0.2", (), "on"),
        (4, "30", "0.2", (), "on"),
        (5, "30", "0.2", (), "off"),
        # Coût : bloque à 0,5 et au-dessus
        (10, "20", "0.49", (), "on"),
        (10, "20", "0.5", (), "off"),
        (10, "10", "0.75", ("switch.eclairage_wc_bas",), "off"),
        # Coût inconnu : autorisé
        (10, "10", "unavailable", ("switch.eclairage_wc_bas",), "on"),
        (10, "10", "unknown", ("switch.eclairage_wc_bas",), "on"),
        # Température inconnue : seule la partie météo est fausse
        (14, "unavailable", "0.2", (), "off"),
        (14, "unavailable", "0.2", ("switch.hotte_power_state",), "on"),
    ],
)
async def test_truth_table(hass, freezer, hour, temp, cost, on, expected):
    await _setup(hass, freezer, hour, temp=temp, cost=cost, on=on)
    assert _state(hass) == expected


async def test_plages_horaires_sans_changement_de_temperature(hass, freezer):
    """Le point 2 : la plage 13h-15h s'ouvre et se ferme toute seule."""
    t, _ = await _setup(hass, freezer, 12, 58, temp="10")
    assert _state(hass) == "off"
    t = await _advance(hass, freezer, t, timedelta(minutes=2))   # 13:00:30
    assert _state(hass) == "on"
    t = await _advance(hass, freezer, t, timedelta(hours=2))     # 15:00:30
    assert _state(hass) == "off"


async def test_suit_les_changements_d_etat(hass, freezer):
    await _setup(hass, freezer, 10, temp="10")
    assert _state(hass) == "off"
    hass.states.async_set("switch.eclairage_salle_de_bains", "on")
    await hass.async_block_till_done()
    assert _state(hass) == "on"
    hass.states.async_set("sensor.energy_tempo_cost", "0.76")
    await hass.async_block_till_done()
    assert _state(hass) == "off"
    hass.states.async_set("sensor.energy_tempo_cost", "0.2")
    hass.states.async_set("switch.eclairage_salle_de_bains", "off")
    await hass.async_block_till_done()
    assert _state(hass) == "off"


# --- Automatisation « VMC Auto » --------------------------------------------

# Pour les automatisations, le délai « for » d'un déclencheur est un minuteur de
# la boucle asyncio : freezer avance l'heure et l'horloge de la boucle ensemble.

async def _setup_real(hass, freezer, temp, automation):
    """Heure figée à 10h00 (Paris) : 10 °C ne demande pas de ventilation."""
    freezer.move_to(datetime(2026, 12, 7, 9, 0, 30, tzinfo=dt_util.UTC))
    await hass.config.async_set_time_zone("Europe/Paris")
    for e in LIGHTS:
        hass.states.async_set(e, "off")
    hass.states.async_set("sensor.villeveyrac_temperature", temp)
    hass.states.async_set("sensor.energy_tempo_cost", "0.2")
    hass.states.async_set("fan.vmc", "off")
    tpl = yaml.safe_load(open(os.path.join(OUT, "templates/vmc.yaml")))
    assert await async_setup_component(hass, "template", {"template": tpl})
    calls = {
        "on": async_mock_service(hass, "fan", "turn_on"),
        "off": async_mock_service(hass, "fan", "turn_off"),
    }
    auto = yaml.safe_load(open(os.path.join(OUT, "vmc_automation.yaml")))
    assert await async_setup_component(hass, "automation", {"automation": auto})
    await hass.async_block_till_done()
    return timedelta(0), calls


async def _advance_real(hass, freezer, t, delta):
    """Avance le temps par pas de 1 s (un minuteur échu part au pas suivant)."""
    end = t + delta
    while t < end:
        step = min(timedelta(seconds=1), end - t)
        t += step
        freezer.tick(step)
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
    return t

async def test_marche_apres_2_min_arret_apres_10_min(hass, freezer):
    t, calls = await _setup_real(hass, freezer, temp="10", automation=True)
    hass.states.async_set("switch.eclairage_douche_haut", "on")
    await hass.async_block_till_done()
    t = await _advance_real(hass, freezer, t, timedelta(seconds=119))
    assert len(calls["on"]) == 0
    t = await _advance_real(hass, freezer, t, timedelta(seconds=2))
    assert len(calls["on"]) == 1
    assert calls["on"][0].data["entity_id"] == ["fan.vmc"]

    hass.states.async_set("switch.eclairage_douche_haut", "off")
    await hass.async_block_till_done()
    t = await _advance_real(hass, freezer, t, timedelta(minutes=9, seconds=59))
    assert len(calls["off"]) == 0
    t = await _advance_real(hass, freezer, t, timedelta(seconds=2))
    assert len(calls["off"]) == 1
    assert calls["off"][0].data["entity_id"] == ["fan.vmc"]


async def test_demande_breve_ne_demarre_pas(hass, freezer):
    t, calls = await _setup_real(hass, freezer, temp="10", automation=True)
    hass.states.async_set("switch.eclairage_wc_haut", "on")
    await hass.async_block_till_done()
    t = await _advance_real(hass, freezer, t, timedelta(minutes=1))
    hass.states.async_set("switch.eclairage_wc_haut", "off")
    await hass.async_block_till_done()
    t = await _advance_real(hass, freezer, t, timedelta(minutes=5))
    assert len(calls["on"]) == 0


async def test_rallumage_avant_10_min_annule_l_arret(hass, freezer):
    t, calls = await _setup_real(hass, freezer, temp="10", automation=True)
    hass.states.async_set("switch.eclairage_salle_de_bains", "on")
    await hass.async_block_till_done()
    t = await _advance_real(hass, freezer, t, timedelta(minutes=3))
    assert len(calls["on"]) == 1
    hass.states.async_set("switch.eclairage_salle_de_bains", "off")
    await hass.async_block_till_done()
    t = await _advance_real(hass, freezer, t, timedelta(minutes=5))
    hass.states.async_set("switch.eclairage_salle_de_bains", "on")
    await hass.async_block_till_done()
    t = await _advance_real(hass, freezer, t, timedelta(minutes=20))
    assert len(calls["off"]) == 0


async def test_cout_eleve_arrete_apres_10_min(hass, freezer):
    t, calls = await _setup_real(hass, freezer, temp="20", automation=True)
    hass.states.async_set("sensor.energy_tempo_cost", "0.76")
    await hass.async_block_till_done()
    assert _state(hass) == "off"
    t = await _advance_real(hass, freezer, t, timedelta(minutes=10, seconds=1))
    assert len(calls["off"]) == 1


async def test_demarrage_home_assistant(hass, freezer):
    """Au démarrage de HA, la VMC est mise dans l'état demandé sans attendre."""
    from homeassistant.core import CoreState
    hass.set_state(CoreState.not_running)
    t, calls = await _setup_real(hass, freezer, temp="20", automation=True)
    await hass.async_start()
    await hass.async_block_till_done()
    assert len(calls["on"]) == 1 and len(calls["off"]) == 0
