//! A private experiment provider for scripts/poc.py. No host registration.
use graph_contracts_poc::evaluation::{Evaluator, NativeEvaluator};
use serde::Deserialize;
use serde_json::{Value, json};
use std::future::{Future, poll_fn};
use std::io;
use std::pin::pin;
use std::task::{Context, Poll, Waker};

#[derive(Clone, Copy, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Variant {
    Staged,
    WriteOld,
    PublishEarly,
}

async fn ticket(counter: &mut u8) -> u8 {
    let mut paused = false;
    poll_fn(|cx| {
        if paused {
            Poll::Ready(())
        } else {
            paused = true;
            cx.waker().wake_by_ref();
            Poll::Pending
        }
    })
    .await;
    let value = *counter;
    *counter += 1;
    value
}

async fn take_two(counter: &mut u8, variant: Variant) -> u8 {
    let initial = *counter;
    let mut local = initial;
    let first = ticket(&mut local).await;
    match variant {
        Variant::Staged => {}
        Variant::WriteOld => *counter = initial,
        Variant::PublishEarly => *counter = local,
    }
    let second = ticket(&mut local).await;
    *counter = local;
    first + second
}

fn observe(start: u8, polls: u8, variant: Variant) -> Value {
    let mut counter = start;
    let result = {
        let mut future = pin!(take_two(&mut counter, variant));
        let mut cx = Context::from_waker(Waker::noop());
        (0..polls).find_map(|_| match future.as_mut().poll(&mut cx) {
            Poll::Ready(value) => Some(value),
            Poll::Pending => None,
        })
    }; // Drop the future before inspecting the externally visible counter.
    json!({"start": start, "result": result, "next": counter})
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Trial {
    variant: Variant,
    polls: u8,
    contract: Value,
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    match args.as_slice() {
        [flag] if flag == "--version" => {
            println!("tickets {}", env!("CARGO_PKG_VERSION"));
            return Ok(());
        }
        [mode] if mode == "provider" => {}
        [flag, _, mode] if flag == "--cue" && mode == "provider" => {}
        _ => return Err("Expected provider mode".into()),
    }
    let request: Value = serde_json::from_reader(io::stdin().lock())?;
    if request["name"] != "tickets.observe" {
        return Err("Expected tickets.observe".into());
    }
    let trial: Trial = serde_json::from_value(request["arguments"].clone())?;
    if trial.polls > 3 {
        return Err("Poll budget outside 0..=3".into());
    }
    let rows = Value::Array(
        (0..100)
            .map(|start| observe(start, trial.polls, trial.variant))
            .collect(),
    );
    let report = NativeEvaluator.evaluate(&trial.contract, &rows);
    let result = json!({"status": report.status, "evaluation": report, "observations": rows});
    println!("{result}");
    Ok(())
}
