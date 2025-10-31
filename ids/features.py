"""Feature extraction helpers for network packets."""
from __future__ import annotations

from typing import Dict

from scapy.layers.inet import IP, TCP, UDP  # type: ignore


class PacketFeatureExtractor:
    """Extract lightweight features suitable for ML models."""

    def transform_packet(self, packet) -> Dict[str, float]:
        features: Dict[str, float] = {
            "packet_length": float(len(packet)),
            "is_tcp": 1.0 if packet.haslayer(TCP) else 0.0,
            "is_udp": 1.0 if packet.haslayer(UDP) else 0.0,
            "src_port": 0.0,
            "dst_port": 0.0,
            "ip_flags": 0.0,
            "ttl": 0.0,
            "tcp_flags": 0.0,
        }

        if packet.haslayer(IP):
            ip_layer = packet.getlayer(IP)
            features.update(
                {
                    "ip_flags": float(ip_layer.flags),
                    "ttl": float(ip_layer.ttl),
                }
            )

        if packet.haslayer(TCP):
            tcp_layer = packet.getlayer(TCP)
            features.update(
                {
                    "src_port": float(tcp_layer.sport),
                    "dst_port": float(tcp_layer.dport),
                    "tcp_flags": float(tcp_layer.flags),
                }
            )
        elif packet.haslayer(UDP):
            udp_layer = packet.getlayer(UDP)
            features.update(
                {
                    "src_port": float(udp_layer.sport),
                    "dst_port": float(udp_layer.dport),
                }
            )
        return features
