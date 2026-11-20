import pytest

from dt_catgard.config import ASSUMPTIONS, Config, load_config


def test_default_yaml_matches_dissertation_values():
    cfg = load_config("configs/default.yaml")
    assert (cfg.telemetry.tick_ms, cfg.telemetry.window, cfg.telemetry.horizon) == (100, 20, 3)
    assert (cfg.data.split.train, cfg.data.split.val, cfg.data.split.test) == (0.7, 0.1, 0.2)
    m = cfg.model
    assert (m.hidden_dim, m.num_heads, m.gat_dropout, m.tcn_channels, m.tcn_kernel_size, m.bilstm_hidden,
            m.attn_dim) == (128, 4, 0.1, 128, 3, 128, 128)
    assert (cfg.train.lr, cfg.train.weight_decay, cfg.train.epochs, cfg.train.seeds) == (1e-3, 1e-4, 30, 30)
    r = cfg.response
    assert (r.population, r.generations, r.crossover, r.rho, r.dwell_s) == (60, 20, 0.9, 0.85, 2.0)
    assert cfg.calibration.eps_percentile == 99.0 and cfg.twin.max_skew_ms == 1.0 and cfg.twin.max_fill_ticks == 2


def test_demo_extends_default_and_overrides():
    cfg = load_config("configs/demo.yaml", {"train.epochs": 2})
    assert cfg.train.epochs == 2 and cfg.data.generator.n_runs == 12
    assert cfg.model.hidden_dim == 128          # inherited
    c2 = cfg.replace(**{"model.use_graph": False})
    assert c2.model.use_graph is False and cfg.model.use_graph is True
    with pytest.raises(KeyError):
        Config().replace(**{"model.no_such_key": 1})


def test_assumptions_listed():
    assert "twin.alpha" in ASSUMPTIONS and "model.readout" in ASSUMPTIONS

