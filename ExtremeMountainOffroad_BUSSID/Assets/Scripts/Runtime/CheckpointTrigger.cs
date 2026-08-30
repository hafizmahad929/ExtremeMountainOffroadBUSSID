// CheckpointTrigger.cs
// -----------------------------------------------------------------------
// Extreme Mountain Offroad - runtime checkpoint logic.
//
// Attached to each checkpoint trigger volume (START, CP1-CP5, FINISH) by
// GenerateCheckpoints.cs. This is a generic, dependency-free implementation
// using Unity's standard trigger callbacks (OnTriggerEnter) so it works
// whether the final target is:
//   (a) BUSSID's native map checkpoint/finish system (if the Mod Tools
//       expose their own checkpoint component, replace/wire this script's
//       events to that component - see README "Remaining Build Step"), or
//   (b) a custom Unity-side race manager for testing the map in a plain
//       Unity scene before exporting.
//
// This script intentionally does not reference any BUSSID-specific API
// (none are publicly documented/available in this environment), so it is
// safe to compile standalone and adapt once the BUSSID SDK's exact
// checkpoint API is confirmed against current Mod Tools documentation.
// -----------------------------------------------------------------------
using UnityEngine;

public class CheckpointTrigger : MonoBehaviour
{
    [Tooltip("Matches the id from checkpoints.json, e.g. START, CP1..CP5, FINISH")]
    public string checkpointId;

    [Tooltip("Sequence order, 0-based, START=0 ... FINISH=last")]
    public int order;

    public bool isStart;
    public bool isFinish;

    // Simple static race-state tracker for in-editor / non-BUSSID testing.
    private static int s_highestOrderReached = -1;

    private void OnTriggerEnter(Collider other)
    {
        // BUSSID vehicles are typically tagged "Player" or identified by a
        // bus/vehicle root component; adjust the tag check to match whatever
        // tag the BUSSID Mod Tools assign to the player vehicle in your
        // project once confirmed.
        if (!other.CompareTag("Player")) return;

        if (isStart)
        {
            s_highestOrderReached = 0;
            Debug.Log("[ExtremeMountainOffroad] Race started.");
            return;
        }

        if (order == s_highestOrderReached + 1)
        {
            s_highestOrderReached = order;
            Debug.Log($"[ExtremeMountainOffroad] Checkpoint reached: {checkpointId}");

            if (isFinish)
            {
                Debug.Log("[ExtremeMountainOffroad] FINISH reached — route complete.");
            }
        }
        else
        {
            Debug.Log($"[ExtremeMountainOffroad] Checkpoint {checkpointId} touched out of order " +
                      "(ignored - re-drive the correct sequence).");
        }
    }

    private void OnDrawGizmos()
    {
        Gizmos.color = isStart ? Color.green : (isFinish ? Color.red : Color.yellow);
        SphereCollider sc = GetComponent<SphereCollider>();
        float r = sc != null ? sc.radius : 10f;
        Gizmos.DrawWireSphere(transform.position, r);
    }
}
