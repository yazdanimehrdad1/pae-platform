-- The shipped config of each default site, kept apart from `sites` so a default site the user
-- edited can always be reset to it (GET /api/sites/{name}/default-config, then save it). Only
-- migrations write it (read-only for the API). The configs are 0003's with the Modbus slots 0007 writes in, i.e. what a
-- freshly migrated `sites` holds. Changing a default site for everyone = a new migration that
-- updates this table (and `sites`, if stored sites should change too).

CREATE TABLE IF NOT EXISTS default_site_configs (
    name TEXT PRIMARY KEY,
    config JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO default_site_configs (name, config) VALUES ('2bess_1pv', $site${
  "schema_version": 1,
  "site": {
    "name": "Reference site: 2 x 2.5 MW / 10 MWh BESS + 5 MWac PV + 3 MW load"
  },
  "simulation": {
    "step_s": 1.0,
    "start_time": "2026-06-21T06:00:00Z",
    "speed": 1.0,
    "start_step": 0,
    "autostart": true,
    "test_mode": false,
    "seed": 42,
    "history_size": 3600
  },
  "grid": {
    "vn_kv": 12.47,
    "vm_pu": 1.0,
    "va_degree": 0.0,
    "sc_mva": 100.0,
    "x_r": 5.0
  },
  "poi": {
    "line": {
      "length_km": 0.5,
      "r_ohm_per_km": 0.306,
      "x_ohm_per_km": 0.35,
      "c_nf_per_km": 0.0,
      "max_i_ka": 0.6
    },
    "breaker": {
      "closed": true
    }
  },
  "collectors": [
    {
      "id": "mv1",
      "feeder": null
    }
  ],
  "bess": [
    {
      "id": "bess1",
      "name": "BESS 1",
      "modbus_slot": 0,
      "collector": "mv1",
      "inverter": {
        "s_rated_kva": 2750.0,
        "p_discharge_max_kw": 2500.0,
        "p_charge_max_kw": 2500.0,
        "v_lv_kv": 0.48,
        "priority": "p",
        "ramp_kw_per_s": 500.0
      },
      "battery": {
        "capacity_kwh": 10000.0,
        "soc_min_pct": 5.0,
        "soc_max_pct": 95.0,
        "soc_initial_pct": 50.0,
        "efficiency": {
          "charge": 0.95,
          "discharge": 0.95,
          "round_trip": null
        },
        "aux_load_kw": 15.0
      },
      "transformer": {
        "s_rated_kva": 2750.0,
        "vn_hv_kv": 12.47,
        "vn_lv_kv": 0.48,
        "z_pct": 5.75,
        "x_r": 7.0,
        "no_load_loss_kw": 2.5,
        "i0_pct": 0.2
      },
      "breaker": {
        "closed": true
      }
    },
    {
      "id": "bess2",
      "name": "BESS 2",
      "modbus_slot": 1,
      "collector": "mv1",
      "inverter": {
        "s_rated_kva": 2750.0,
        "p_discharge_max_kw": 2500.0,
        "p_charge_max_kw": 2500.0,
        "v_lv_kv": 0.48,
        "priority": "p",
        "ramp_kw_per_s": 500.0
      },
      "battery": {
        "capacity_kwh": 10000.0,
        "soc_min_pct": 5.0,
        "soc_max_pct": 95.0,
        "soc_initial_pct": 50.0,
        "efficiency": {
          "charge": 0.95,
          "discharge": 0.95,
          "round_trip": null
        },
        "aux_load_kw": 15.0
      },
      "transformer": {
        "s_rated_kva": 2750.0,
        "vn_hv_kv": 12.47,
        "vn_lv_kv": 0.48,
        "z_pct": 5.75,
        "x_r": 7.0,
        "no_load_loss_kw": 2.5,
        "i0_pct": 0.2
      },
      "breaker": {
        "closed": true
      }
    }
  ],
  "pv": [
    {
      "id": "pv1",
      "name": "PV 1",
      "modbus_slot": 0,
      "collector": "mv1",
      "dc_kwp": 6500.0,
      "loss_factor": 0.0,
      "inverter": {
        "s_rated_kva": 5500.0,
        "p_max_kw": 5000.0,
        "v_lv_kv": 0.48,
        "priority": "p"
      },
      "availability": {
        "scenario": "clear_sky_high",
        "scale": 1.0,
        "loop": true,
        "source": "ac_kw"
      },
      "transformer": {
        "s_rated_kva": 5500.0,
        "vn_hv_kv": 12.47,
        "vn_lv_kv": 0.48,
        "z_pct": 6.0,
        "x_r": 8.0,
        "no_load_loss_kw": 4.5,
        "i0_pct": 0.2
      },
      "breaker": {
        "closed": true
      }
    }
  ],
  "loads": [
    {
      "id": "load1",
      "name": "Site load",
      "modbus_slot": 0,
      "bus": "poi",
      "profile": {
        "scenario": "high_demand",
        "scale": 1.0,
        "loop": true
      },
      "noise": {
        "p_std_pct": 1.0,
        "q_std_pct": 1.0
      },
      "transformer": null,
      "breaker": {
        "closed": true
      }
    }
  ],
  "meters": [
    {
      "id": "m_bess1",
      "name": "m:bess1",
      "modbus_slot": 1,
      "transformer": "bess1"
    },
    {
      "id": "m_bess2",
      "name": "m:bess2",
      "modbus_slot": 2,
      "transformer": "bess2"
    },
    {
      "id": "m_pv1",
      "name": "m:pv1",
      "modbus_slot": 3,
      "transformer": "pv1"
    }
  ],
  "interfaces": {
    "http": {
      "enabled": true
    },
    "modbus": {
      "enabled": true
    },
    "dnp3": {
      "enabled": false
    }
  }
}$site$)
    ON CONFLICT (name) DO UPDATE SET config = EXCLUDED.config, updated_at = now();

INSERT INTO default_site_configs (name, config) VALUES ('1bess_1pv', $site${
  "schema_version": 1,
  "site": {
    "name": "Small site: 1 x 2.5 MW / 10 MWh BESS + 5 MWac PV (irradiance) + load"
  },
  "simulation": {
    "step_s": 1.0,
    "start_time": "2026-06-21T06:00:00Z",
    "speed": 1.0,
    "start_step": 0,
    "autostart": true,
    "test_mode": false,
    "seed": 1,
    "history_size": 3600
  },
  "grid": {
    "vn_kv": 12.47,
    "vm_pu": 1.0,
    "va_degree": 0.0,
    "sc_mva": 100.0,
    "x_r": 5.0
  },
  "poi": {
    "line": null,
    "breaker": {
      "closed": true
    }
  },
  "collectors": [
    {
      "id": "mv1",
      "feeder": null
    }
  ],
  "bess": [
    {
      "id": "bess1",
      "name": null,
      "modbus_slot": 0,
      "collector": "mv1",
      "inverter": {
        "s_rated_kva": 2750.0,
        "p_discharge_max_kw": 2500.0,
        "p_charge_max_kw": 2500.0,
        "v_lv_kv": 0.69,
        "priority": "p",
        "ramp_kw_per_s": 500.0
      },
      "battery": {
        "capacity_kwh": 10000.0,
        "soc_min_pct": 5.0,
        "soc_max_pct": 95.0,
        "soc_initial_pct": 50.0,
        "efficiency": {
          "charge": null,
          "discharge": null,
          "round_trip": 0.9
        },
        "aux_load_kw": 0.0
      },
      "transformer": {
        "s_rated_kva": 2750.0,
        "vn_hv_kv": 12.47,
        "vn_lv_kv": 0.69,
        "z_pct": 5.75,
        "x_r": 7.0,
        "no_load_loss_kw": 0.0,
        "i0_pct": 0.0
      },
      "breaker": {
        "closed": true
      }
    }
  ],
  "pv": [
    {
      "id": "pv1",
      "name": null,
      "modbus_slot": 0,
      "collector": "mv1",
      "dc_kwp": 6500.0,
      "loss_factor": 0.05,
      "inverter": {
        "s_rated_kva": 5500.0,
        "p_max_kw": 5000.0,
        "v_lv_kv": 0.69,
        "priority": "p"
      },
      "availability": {
        "scenario": "cloudy_dynamic",
        "scale": 1.0,
        "loop": true,
        "source": "irradiance"
      },
      "transformer": {
        "s_rated_kva": 5500.0,
        "vn_hv_kv": 12.47,
        "vn_lv_kv": 0.69,
        "z_pct": 6.0,
        "x_r": 8.0,
        "no_load_loss_kw": 0.0,
        "i0_pct": 0.0
      },
      "breaker": {
        "closed": true
      }
    }
  ],
  "loads": [
    {
      "id": "load1",
      "name": null,
      "modbus_slot": 0,
      "bus": "poi",
      "profile": {
        "scenario": "low_demand",
        "scale": 1.0,
        "loop": true
      },
      "noise": null,
      "transformer": null,
      "breaker": {
        "closed": true
      }
    }
  ],
  "meters": [],
  "interfaces": {
    "http": {
      "enabled": true
    },
    "modbus": {
      "enabled": false
    },
    "dnp3": {
      "enabled": false
    }
  }
}$site$)
    ON CONFLICT (name) DO UPDATE SET config = EXCLUDED.config, updated_at = now();

INSERT INTO default_site_configs (name, config) VALUES ('3bess_2pv', $site${
  "schema_version": 1,
  "site": {
    "name": "3 x BESS + 2 x PV on two collectors, load behind its own transformer"
  },
  "simulation": {
    "step_s": 1.0,
    "start_time": "2026-06-21T06:00:00Z",
    "speed": 1.0,
    "start_step": 0,
    "autostart": true,
    "test_mode": false,
    "seed": 7,
    "history_size": 3600
  },
  "grid": {
    "vn_kv": 12.47,
    "vm_pu": 1.0,
    "va_degree": 0.0,
    "sc_mva": 100.0,
    "x_r": 5.0
  },
  "poi": {
    "line": {
      "length_km": 0.5,
      "r_ohm_per_km": 0.306,
      "x_ohm_per_km": 0.35,
      "c_nf_per_km": 0.0,
      "max_i_ka": 0.6
    },
    "breaker": {
      "closed": true
    }
  },
  "collectors": [
    {
      "id": "mv1",
      "feeder": {
        "length_km": 0.3,
        "r_ohm_per_km": 0.206,
        "x_ohm_per_km": 0.33,
        "c_nf_per_km": 250.0,
        "max_i_ka": 0.5
      }
    },
    {
      "id": "mv2",
      "feeder": {
        "length_km": 0.8,
        "r_ohm_per_km": 0.206,
        "x_ohm_per_km": 0.33,
        "c_nf_per_km": 250.0,
        "max_i_ka": 0.5
      }
    }
  ],
  "bess": [
    {
      "id": "bess1",
      "name": null,
      "modbus_slot": 0,
      "collector": "mv1",
      "inverter": {
        "s_rated_kva": 2750.0,
        "p_discharge_max_kw": 2500.0,
        "p_charge_max_kw": 2500.0,
        "v_lv_kv": 0.69,
        "priority": "p",
        "ramp_kw_per_s": 500.0
      },
      "battery": {
        "capacity_kwh": 10000.0,
        "soc_min_pct": 5.0,
        "soc_max_pct": 95.0,
        "soc_initial_pct": 50.0,
        "efficiency": {
          "charge": 0.95,
          "discharge": 0.95,
          "round_trip": null
        },
        "aux_load_kw": 15.0
      },
      "transformer": {
        "s_rated_kva": 2750.0,
        "vn_hv_kv": 12.47,
        "vn_lv_kv": 0.69,
        "z_pct": 5.75,
        "x_r": 7.0,
        "no_load_loss_kw": 2.5,
        "i0_pct": 0.2
      },
      "breaker": {
        "closed": true
      }
    },
    {
      "id": "bess2",
      "name": null,
      "modbus_slot": 1,
      "collector": "mv1",
      "inverter": {
        "s_rated_kva": 2750.0,
        "p_discharge_max_kw": 2500.0,
        "p_charge_max_kw": 2500.0,
        "v_lv_kv": 0.69,
        "priority": "p",
        "ramp_kw_per_s": 500.0
      },
      "battery": {
        "capacity_kwh": 10000.0,
        "soc_min_pct": 5.0,
        "soc_max_pct": 95.0,
        "soc_initial_pct": 70.0,
        "efficiency": {
          "charge": 0.95,
          "discharge": 0.95,
          "round_trip": null
        },
        "aux_load_kw": 15.0
      },
      "transformer": {
        "s_rated_kva": 2750.0,
        "vn_hv_kv": 12.47,
        "vn_lv_kv": 0.69,
        "z_pct": 5.75,
        "x_r": 7.0,
        "no_load_loss_kw": 2.5,
        "i0_pct": 0.2
      },
      "breaker": {
        "closed": true
      }
    },
    {
      "id": "bess3",
      "name": null,
      "modbus_slot": 2,
      "collector": "mv2",
      "inverter": {
        "s_rated_kva": 2750.0,
        "p_discharge_max_kw": 2500.0,
        "p_charge_max_kw": 2500.0,
        "v_lv_kv": 0.69,
        "priority": "p",
        "ramp_kw_per_s": 500.0
      },
      "battery": {
        "capacity_kwh": 10000.0,
        "soc_min_pct": 5.0,
        "soc_max_pct": 95.0,
        "soc_initial_pct": 90.0,
        "efficiency": {
          "charge": 0.95,
          "discharge": 0.95,
          "round_trip": null
        },
        "aux_load_kw": 15.0
      },
      "transformer": {
        "s_rated_kva": 2750.0,
        "vn_hv_kv": 12.47,
        "vn_lv_kv": 0.69,
        "z_pct": 5.75,
        "x_r": 7.0,
        "no_load_loss_kw": 2.5,
        "i0_pct": 0.2
      },
      "breaker": {
        "closed": true
      }
    }
  ],
  "pv": [
    {
      "id": "pv1",
      "name": null,
      "modbus_slot": 0,
      "collector": "mv1",
      "dc_kwp": 3250.0,
      "loss_factor": 0.0,
      "inverter": {
        "s_rated_kva": 2750.0,
        "p_max_kw": 2500.0,
        "v_lv_kv": 0.69,
        "priority": "p"
      },
      "availability": {
        "scenario": "clear_sky_high",
        "scale": 0.5,
        "loop": true,
        "source": "ac_kw"
      },
      "transformer": {
        "s_rated_kva": 2750.0,
        "vn_hv_kv": 12.47,
        "vn_lv_kv": 0.69,
        "z_pct": 6.0,
        "x_r": 8.0,
        "no_load_loss_kw": 2.5,
        "i0_pct": 0.2
      },
      "breaker": {
        "closed": true
      }
    },
    {
      "id": "pv2",
      "name": null,
      "modbus_slot": 1,
      "collector": "mv2",
      "dc_kwp": 3250.0,
      "loss_factor": 0.0,
      "inverter": {
        "s_rated_kva": 2750.0,
        "p_max_kw": 2500.0,
        "v_lv_kv": 0.69,
        "priority": "p"
      },
      "availability": {
        "scenario": "clear_sky_high",
        "scale": 0.5,
        "loop": true,
        "source": "ac_kw"
      },
      "transformer": {
        "s_rated_kva": 2750.0,
        "vn_hv_kv": 12.47,
        "vn_lv_kv": 0.69,
        "z_pct": 6.0,
        "x_r": 8.0,
        "no_load_loss_kw": 2.5,
        "i0_pct": 0.2
      },
      "breaker": {
        "closed": true
      }
    }
  ],
  "loads": [
    {
      "id": "load1",
      "name": null,
      "modbus_slot": 0,
      "bus": "poi",
      "profile": {
        "scenario": "evening_peak",
        "scale": 1.0,
        "loop": true
      },
      "noise": {
        "p_std_pct": 1.0,
        "q_std_pct": 1.0
      },
      "transformer": {
        "s_rated_kva": 4000.0,
        "vn_hv_kv": 12.47,
        "vn_lv_kv": 0.48,
        "z_pct": 5.75,
        "x_r": 6.0,
        "no_load_loss_kw": 3.5,
        "i0_pct": 0.3
      },
      "breaker": {
        "closed": true
      }
    }
  ],
  "meters": [],
  "interfaces": {
    "http": {
      "enabled": true
    },
    "modbus": {
      "enabled": false
    },
    "dnp3": {
      "enabled": false
    }
  }
}$site$)
    ON CONFLICT (name) DO UPDATE SET config = EXCLUDED.config, updated_at = now();
