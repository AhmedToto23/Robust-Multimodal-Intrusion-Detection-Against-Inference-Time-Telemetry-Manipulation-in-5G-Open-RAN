"""Behaviour of trust_fusion.py on small synthetic arrays."""
import re

import numpy as np
import pytest

import trust_fusion as tf
from conftest import ROOT


@pytest.fixture()
def fitted():
    rng = np.random.default_rng(0)
    net, rad = rng.normal(size=(400, 6)), rng.normal(size=(400, 5))
    p = rng.uniform(0.01, 0.05, size=400)
    fuser = tf.TrustAwareFusion(tf.TrustFusionConfig())
    fuser.fit_train(net, rad, np.median(net, axis=0), np.median(rad, axis=0), p, p)
    fuser.calibrate_validation_clean(net[:100], rad[:100], p[:100], p[:100])
    return fuser, net, rad, p


def test_weights_and_probabilities_are_valid(fitted):
    fuser, net, rad, p = fitted
    out = fuser.fuse(net, rad, p, p)
    assert np.allclose(out.weight_network + out.weight_radio, 1.0, atol=1e-6)
    assert ((out.p_fused >= 0) & (out.p_fused <= 1)).all()
    assert np.allclose(out.p_fused, p, atol=1e-6)  # agreeing sensors: fusion returns their value


def test_out_of_range_sensor_loses_weight(fitted):
    fuser, net, rad, p = fitted
    out = fuser.fuse(net + 25.0, rad, np.full(400, 0.9), p)
    assert out.trust_network.mean() < out.trust_radio.mean()
    assert out.p_fused.mean() < 0.5


def test_calibration_respects_bounds(fitted):
    config = fitted[0].config
    assert 0.35 <= config.beta <= 3.0 and 0.05 <= config.tau_unc <= 0.45


def test_input_validation(fitted):
    fuser, net, rad, p = fitted
    with pytest.raises(ValueError):
        fuser.fuse(net, rad, p, p[:-1])
    with pytest.raises(ValueError):
        fuser.fuse(net[:, :-1], rad, p, p)
    with pytest.raises(ValueError):
        tf.TrustFusionConfig(w_mahalanobis=0, w_tail=0, w_dropout=0, w_confidence=0).active_weights()


def test_yaml_values_equal_code_defaults():
    # Parsed by hand so that the check also runs where PyYAML is not installed.
    text = (ROOT / "trust_config.yaml").read_text(encoding="utf-8")
    block = text.split("\ntrust:")[1].split("\ncalibration:")[0]
    values = {k: float(v) for k, v in re.findall(r"^  (\w+):\s*([-\d.e]+)", block, re.M)}
    defaults = tf.TrustFusionConfig().to_dict()
    assert len(values) >= 14
    assert all(defaults[k] == pytest.approx(v) for k, v in values.items())


def test_from_yaml():
    pytest.importorskip("yaml")
    assert tf.TrustFusionConfig.from_yaml(ROOT / "trust_config.yaml") == tf.TrustFusionConfig()
