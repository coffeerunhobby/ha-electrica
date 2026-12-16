# Electrica România — Integrare Home Assistant

[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5?logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Integrare neoficială Home Assistant pentru **Electrica România**
([myelectrica.ro](https://www.myelectrica.ro)). Aduce în Home Assistant facturile,
soldul, indexul contorului, istoricul citirilor și consumul — plus posibilitatea
de a **trimite autocitirea** direct din Home Assistant.

> ⚠️ Proiect dezvoltat de comunitate, neafiliat cu Electrica România.
> Funcționează prin API-ul folosit de portalul myelectrica.ro.

---

## Funcționalități

- Autentificare simplă cu e-mail și parolă (**fără 2FA**).
- Un **dispozitiv per loc de consum (NLC)**, denumit după adresă.
- Senzori pentru: sold de plată, ultima factură, scadență, restanțe, indexul
  contorului, fereastra de autocitire, consumul convenit și ultima plată.
- **Consumul apare nativ în Energy Dashboard** (statistici pe termen lung).
- **Trimitere autocitire** din Home Assistant, cu verificări de siguranță.
- Istoric disponibil ca atribute: toate citirile de contor returnate de API,
  plus ultimele 12 facturi și ultimele 12 plăți.

---

## Instalare

### Prin HACS

1. **HACS** → meniul ⋮ → **Custom repositories**.
2. Adaugă `https://github.com/coffeerunhobby/ha-electrica`, categoria
   **Integration** → **Add**.
3. Caută **Electrica România** → **Download** → repornește Home Assistant.

### Manual

Copiază `custom_components/electrica` în `config/custom_components` și
repornește Home Assistant.

---

## Configurare

**Settings → Devices & Services → Add Integration → Electrica**, apoi introdu
e-mailul și parola contului myelectrica.ro. Toate locurile de consum sunt
descoperite automat.

### Schimbarea parolei

Dacă îți schimbi parola pe myelectrica.ro, actualizeaz-o în Home Assistant din
**Settings → Devices & Services → Electrica → ⋮ → Reconfigure**. Intrarea este
actualizată pe loc: istoricul, id-urile entităților și setările rămân
neschimbate. Parola este stocată criptat, ca la prima configurare.

---

## Entități

Fiecare **loc de consum (NLC)** este un dispozitiv separat.

| Entitate | Descriere |
| --- | --- |
| `Amount due` | Sold de plată (RON); atribute: factură curentă, istoric |
| `Last invoice` | Valoarea ultimei facturi (RON) |
| `Due date` | Scadența ultimei facturi |
| `Unpaid invoice` | Senzor binar, roșu cât timp există o factură neachitată |
| `Overdue` | `yes` / `no` — o factură neachitată a trecut de scadență |
| `Meter index` | Indexul contorului (kWh); atribute: toate citirile reale |
| `Self-reading window` | `open` / `closed` + perioada de autocitire |
| `Agreed annual consumption` | Consumul convenit (kWh/an) + profilul lunar |
| `Last payment` | Ultima plată (RON) + istoric |
| `Reading to submit` *(number)* | Indexul pregătit pentru trimitere |
| `Submit reading` *(button)* | Trimite autocitirea către Electrica |

> ℹ️ `entity_id`-ul folosește **NLC-ul** (ex. `sensor.electrica_1234567890_amount_due`).
> Adresa rămâne doar ca nume de dispozitiv. Numele entităților sunt în engleză.

---

## Grafice de consum (Energy Dashboard)

Indexul contorului este publicat ca **statistică pe termen lung**
(`electrica:consumption_<nlc>`), deci consumul apare direct în **Energy
Dashboard** și în cardul **Statistics Graph**, fără carduri suplimentare.

> Electrica citește contorul o dată la 2–3 luni. Pentru ca graficul să nu arate
> un singur vârf uriaș în ziua citirii, consumul dintre două citiri reale este
> **distribuit proporțional pe zile**. Citirile reale rămân vizibile ca atribute
> ale senzorului *Meter index* — interpolarea este doar pentru grafic.

---

## Autocitire (trimitere index)

1. Setează valoarea pe entitatea **`Reading to submit`**.
2. Apasă **`Submit reading`**.

Butonul poate fi apăsat **oricând**, nu doar în perioada de autocitire:

| Ce faci | Ce se întâmplă |
| --- | --- |
| Apeși în perioada de autocitire, prima dată | Indexul e salvat local **și trimis la Electrica** |
| Apeși din nou în aceeași perioadă | Doar salvat local — **nu se retrimite** la Electrica |
| Apeși în afara perioadei | Doar salvat local |
| Electrica refuză indexul sau nu răspunde | Salvat local, dar **nu e marcat ca trimis**: vezi eroarea și poți apăsa din nou |

Electrica acceptă o singură autocitire per perioadă, așa că integrarea ține
evidența perioadelor deja trimise (după data de final a ferestrei) și nu
repetă cererea.

**De ce contează:** Electrica citește contorul o dată la 2–3 luni, deci
graficul de consum ar avea foarte puține puncte. Fiecare apăsare adaugă un
punct local, așa că poți citi contorul oricât de des vrei și graficul devine
mai detaliat — independent de ce stochează Electrica.

Trimiterea este refuzată dacă:

- nu ai setat o valoare,
- indexul este **mai mic decât ultima citire** (locală sau oficială — contorul
  nu merge înapoi), sau
- nu se cunoaște seria contorului (doar pentru trimiterea propriu-zisă).

> ℹ️ Atributele butonului arată exact ce va face următoarea apăsare:
> `will_submit_to_electrica`, `window_open`,
> `already_submitted_this_window` și `local_readings`.

> ⚠️ Autocitirea trimisă ajunge la contul tău real de utilități. Verifică
> valoarea înainte de a apăsa. Integrarea **nu trimite niciodată automat**.

> 📈 Citirile locale sunt combinate cu cele oficiale în graficul de consum. Dacă
> Electrica publică ulterior o citire pentru aceeași zi, **cea oficială are
> prioritate** — citirea locală rămâne doar o estimare între două citiri reale.

### Card pentru dashboard

Înlocuiește `1234567890` cu NLC-ul tău (îl vezi în **Developer Tools → States**,
caută `electrica`).

```yaml
type: entities
title: Autocitire Electrica
entities:
  - entity: sensor.electrica_1234567890_self_reading
    name: Perioadă autocitire
  - entity: sensor.electrica_1234567890_meter_index
    name: Ultimul index înregistrat
  - type: divider
  - entity: number.electrica_1234567890_reading_to_submit
    name: Index de trimis
  - entity: button.electrica_1234567890_submit_reading
    name: Trimite indexul
```

Butonul apare gri în afara perioadei de autocitire — este intenționat.

### Notificare când se deschide perioada de autocitire

Cea mai utilă automatizare: perioada durează câteva zile, iar dacă o ratezi
factura se estimează.

```yaml
automation:
  - alias: "Electrica — s-a deschis autocitirea"
    triggers:
      - trigger: state
        entity_id: sensor.electrica_1234567890_self_reading
        to: "open"
    actions:
      - action: notify.mobile_app_telefonul_meu
        data:
          title: "Electrica — trimite indexul"
          message: >-
            Autocitirea este deschisă până la
            {{ state_attr('sensor.electrica_1234567890_self_reading', 'window_end') }}.
            Ultimul index: {{ states('sensor.electrica_1234567890_meter_index') }} kWh.
```

### Card cu buton mare (opțional)

Dacă vrei un buton separat, vizibil doar cât e deschisă perioada:

```yaml
type: conditional
conditions:
  - condition: state
    entity: sensor.electrica_1234567890_self_reading
    state: "open"
card:
  type: button
  entity: button.electrica_1234567890_submit_reading
  name: Trimite indexul
  icon: mdi:send-clock
  show_state: false
```

> 💡 Introdu întâi valoarea în *Index de trimis*, verific-o, apoi apasă butonul.

---

## Confidențialitate

Credențialele sunt stocate local în Home Assistant. Datele personale (NLC, cod
client, nume, adresă, telefon, serie contor, numere de factură) sunt eliminate
automat din datele de diagnosticare.

---

## Licență

[MIT](LICENSE)

## Mărci comerciale

„Electrica" și „Electrica Furnizare" sunt mărci ale deținătorilor de drept.
Aceasta este o integrare neoficială, dezvoltată de comunitate, fără nicio
afiliere cu Electrica România.

„Home Assistant" și logo-ul său sunt mărci ale Open Home Foundation. Această
integrare este o componentă terță, nu un produs oficial Home Assistant.
