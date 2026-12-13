from agent.workflow import run_workflow


if __name__ == "__main__":
    result = run_workflow(
        customer_id=101,
        product_id=501,
        quantity=1,
        amount=500000
    )

    print("\nFINAL RESULT:")
    print(result)
