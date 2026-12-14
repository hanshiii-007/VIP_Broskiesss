
from network import create_default_network
from security import analyze_security
from routing import find_safe_route


def run_guardian():

    print("\n================================")
    print("       Q-NET GUARDIAN")
    print("  QUANTUM NETWORK PROTECTION")
    print("================================")

    # Step 1: Initialize network
    network = create_default_network()

    print("\n[1] INITIALIZING NETWORK...")
    network.display_network()

    # Step 2: Security analysis
    print("\n[2] RUNNING SECURITY ANALYSIS...")

    security_report = analyze_security(network)

    # Step 3: Identify security alerts
    print("\n[3] GUARDIAN DECISION...")

    suspicious = security_report["suspicious_links"]
    inactive = security_report["inactive_links"]
    invalid = security_report["invalid_links"]

    if suspicious or inactive or invalid:

        print("Security issues detected.")
        print("Unsafe links will be excluded from routing.")

    else:

        print("No security anomalies detected.")

    # Step 4: Intelligent routing
    print("\n[4] CALCULATING SAFE ROUTE...")

    find_safe_route(
        network,
        "Alice",
        "Bob"
    )

    # Step 5: Final status
    print("\n================================")
    print("       GUARDIAN SUMMARY")
    print("================================")

    print("Suspicious links:", len(suspicious))
    print("Inactive links:", len(inactive))
    print("Invalid links:", len(invalid))

    print("\nGUARDIAN EXECUTION COMPLETED.")


if __name__ == "__main__":
    run_guardian()
