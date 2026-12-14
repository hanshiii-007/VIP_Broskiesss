"""Shared demonstration policy for BB84 and network routing."""
from math import isfinite

QBER_THRESHOLD = MAX_QBER = 11.0
MIN_SAMPLE_SIZE = 100


def calculate_qber(error_bits, sample_size):
    if not isinstance(error_bits, int) or not isinstance(sample_size, int):
        raise ValueError('Counts must be integers')
    if not 0 <= error_bits <= sample_size:
        raise ValueError('Invalid error or sample count')
    return None if sample_size == 0 else 100 * error_bits / sample_size


def evaluate_link(error_bits, sample_size):
    qber = calculate_qber(error_bits, sample_size)
    if sample_size < MIN_SAMPLE_SIZE or qber is None or qber >= QBER_THRESHOLD:
        return qber, 'REJECTED'
    return qber, 'BELOW_THRESHOLD'


def check_qber(qber):
    if isinstance(qber, bool) or not isinstance(qber, (int, float)):
        return 'INVALID'
    if not isfinite(qber) or not 0 <= qber <= 100:
        return 'INVALID'
    return 'SUSPICIOUS' if qber >= QBER_THRESHOLD else 'NORMAL'


def link_status(data):
    if not data.get('active', False):
        return 'INACTIVE'
    status = check_qber(data.get('qber'))
    if status == 'INVALID':
        return status
    if 'sample_size' in data and data['sample_size'] < MIN_SAMPLE_SIZE:
        return 'INSUFFICIENT_SAMPLE'
    if status == 'SUSPICIOUS':
        return status
    if 'status' in data and data['status'] != 'BELOW_THRESHOLD':
        return 'REJECTED'
    return 'NORMAL'


def analyze_security(network):
    report = {'suspicious_links': [], 'inactive_links': [], 'invalid_links': [],
              'insufficient_links': [], 'rejected_links': []}
    for u, v, data in network.graph.edges(data=True):
        status = link_status(data)
        if status == 'INACTIVE':
            report['inactive_links'].append((u, v))
        elif status == 'INVALID':
            report['invalid_links'].append((u, v))
        elif status == 'INSUFFICIENT_SAMPLE':
            report['insufficient_links'].append((u, v))
        elif status in ('SUSPICIOUS', 'REJECTED'):
            report['suspicious_links'].append((u, v))
        if status != 'NORMAL':
            report['rejected_links'].append((u, v))
    print('Security report:', report)
    return report


if __name__ == '__main__':
    from network import create_default_network
    analyze_security(create_default_network())
