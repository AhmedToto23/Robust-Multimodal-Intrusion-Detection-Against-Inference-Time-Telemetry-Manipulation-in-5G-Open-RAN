from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

INTEGER_SEMANTIC = "A_integer_semantic"
CONTINUOUS = "B_continuous"
DERIVED_SPECIAL = "C_derived_special"


@dataclass(frozen=True)
class FeatureSemantics:
    feature_name: str
    category: str
    rationale: str
    inverse_rounding_safe: bool


def _entry(name: str, category: str, rationale: str, inverse_rounding_safe: bool = False) -> FeatureSemantics:
    return FeatureSemantics(name, category, rationale, inverse_rounding_safe)


NETWORK_FEATURE_SEMANTICS: Mapping[str, FeatureSemantics] = {
    item.feature_name: item
    for item in (
        _entry("pkts", INTEGER_SEMANTIC, "Derived count of deduplicated packets in the 1 s window; documented hard constraint pkts > 0.", True),
        _entry("bytes", INTEGER_SEMANTIC, "Derived count of frame.len bytes in the 1 s window; integer-valued count but float32 standardization loses integer identity.", False),
        _entry("mean_len", DERIVED_SPECIAL, "Derived ratio bytes/pkts; algebraic relationship with min_len and max_len.", False),
        _entry("std_len", DERIVED_SPECIAL, "Derived packet-length dispersion with variance clipped at zero; not recomputable without packet-level rows.", False),
        _entry("min_len", DERIVED_SPECIAL, "Derived minimum frame length; source values are integral bytes but relationship projection may repair it to a continuous value.", True),
        _entry("max_len", DERIVED_SPECIAL, "Derived maximum frame length; source values are integral bytes but relationship projection may repair it to a continuous value.", True),
        _entry("burst_cv", DERIVED_SPECIAL, "Derived coefficient of variation over four sub-bin packet counts; algebraic and not recomputable without packet-level rows.", False),
        _entry("tcp_frac", DERIVED_SPECIAL, "Derived packet-count share constrained to [0, 1] and participating in the protocol-share partition.", False),
        _entry("udp_frac", DERIVED_SPECIAL, "Derived packet-count share constrained to [0, 1] and participating in the protocol-share partition.", False),
        _entry("icmp_frac", DERIVED_SPECIAL, "Derived packet-count share constrained to [0, 1] and participating in the protocol-share partition.", False),
        _entry("other_frac", DERIVED_SPECIAL, "Derived clip(1 - tcp_frac - udp_frac - icmp_frac, 0); near-zero training scale requires raw-domain handling.", False),
        _entry("gtp_frac", CONTINUOUS, "Derived GTP packet share; continuous fraction with a documented [0, 1] range and no extra partition constraint.", False),
        _entry("syn_frac", DERIVED_SPECIAL, "Derived TCP flag share constrained to [0, 1] and bounded by tcp_frac.", False),
        _entry("synack_frac", DERIVED_SPECIAL, "Derived TCP flag share constrained to [0, 1] and bounded by tcp_frac.", False),
        _entry("rst_frac", DERIVED_SPECIAL, "Derived TCP flag share constrained to [0, 1] and bounded by tcp_frac.", False),
        _entry("fin_frac", DERIVED_SPECIAL, "Derived TCP flag share constrained to [0, 1] and bounded by tcp_frac.", False),
        _entry("ackonly_frac", DERIVED_SPECIAL, "Derived TCP flag share constrained to [0, 1] and bounded by tcp_frac.", False),
        _entry("tcp_payload_mean", CONTINUOUS, "Derived mean TCP payload length; continuous ratio with a non-negative range.", False),
        _entry("udp_len_mean", CONTINUOUS, "Derived mean UDP length; continuous ratio with a non-negative range.", False),
        _entry("n_src", INTEGER_SEMANTIC, "Derived count of distinct hashed source addresses; documented hard constraint nonnegative.", True),
        _entry("n_dst", INTEGER_SEMANTIC, "Derived count of distinct hashed destination addresses; documented hard constraint nonnegative.", True),
        _entry("n_sport", INTEGER_SEMANTIC, "Derived count of distinct TCP/UDP source ports; nonnegative count encoded as float64 in the registry.", True),
        _entry("n_dport", INTEGER_SEMANTIC, "Derived count of distinct TCP/UDP destination ports; nonnegative count encoded as float64 in the registry.", True),
        _entry("ent_src", CONTINUOUS, "Derived Shannon entropy of per-source packet counts; continuous non-negative value.", False),
        _entry("ent_dst", CONTINUOUS, "Derived Shannon entropy of per-destination packet counts; continuous non-negative value.", False),
        _entry("ent_dport", CONTINUOUS, "Derived Shannon entropy of per-destination-port packet counts; continuous non-negative value.", False),
        _entry("top_src_share", DERIVED_SPECIAL, "Derived largest per-source packet-count share; algebraic largest-count semantics.", False),
        _entry("top_dst_share", DERIVED_SPECIAL, "Derived largest per-destination packet-count share; algebraic largest-count semantics.", False),
        _entry("top_dport_share", DERIVED_SPECIAL, "Derived largest per-destination-port packet-count share; algebraic largest-count semantics.", False),
    )
}


INTEGER_SEMANTIC_FEATURES = frozenset(
    name for name, item in NETWORK_FEATURE_SEMANTICS.items() if item.category == INTEGER_SEMANTIC
)
INVERSE_ROUNDING_SAFE_FEATURES = frozenset(
    name for name, item in NETWORK_FEATURE_SEMANTICS.items() if item.inverse_rounding_safe
)
INVERSE_ROUNDING_UNSAFE_FEATURES = frozenset(
    name for name, item in NETWORK_FEATURE_SEMANTICS.items()
    if item.inverse_rounding_safe is False and item.category in {INTEGER_SEMANTIC, DERIVED_SPECIAL}
)


def classify_network_feature(feature: str) -> str:
    item = NETWORK_FEATURE_SEMANTICS.get(feature)
    if item is None:
        raise KeyError(f"network feature is not classified: {feature}")
    return item.category


def validate_network_feature_coverage(feature_names: tuple[str, ...] | list[str]) -> bool:
    if set(feature_names) != set(NETWORK_FEATURE_SEMANTICS):
        raise ValueError("network feature classification does not cover the frozen feature order")
    return True
