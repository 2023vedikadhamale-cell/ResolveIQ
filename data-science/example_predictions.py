"""Run sample integration requests against the locally trained pipelines."""
import json
from resolveiq_ml.features import REPORT
from resolveiq_ml.inference import predict_resolution_time, predict_sla_outcome, predict_ticket_category


def main():
    intake = {"initial_opening_hour":9, "initial_day_of_week":0, "initial_month":3,
              "initial_priority":"3 - Moderate","initial_urgency":"2 - Medium","initial_impact":"2 - Medium"}
    samples = {}
    for task, predict, request in [("ticket",predict_ticket_category,"Outlook will not open"),
                                   ("sla",predict_sla_outcome,intake),
                                   ("duration",predict_resolution_time,intake)]:
        samples[task] = {"request":request,"response":predict(request)}
    content = json.dumps(samples,indent=2,allow_nan=False)
    (REPORT/"examples.json").write_text(content+"\n",encoding="utf8")
    print(content)


if __name__=="__main__":
    main()
