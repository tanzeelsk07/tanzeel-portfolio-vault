#include "CombatInputBuffer.h"

void UCombatInputBuffer::QueueAction(FGameplayTag Action, double NowSec, int32 Priority)
{
    if (!Action.IsValid())
    {
        return;
    }

    if (Queue.Num() >= MaxQueueDepth)
    {
        Queue.RemoveAt(0);
    }

    FBufferedAction Entry;
    Entry.ActionTag = Action;
    Entry.TimestampSec = NowSec;
    Entry.Priority = Priority;
    Queue.Add(Entry);
}

bool UCombatInputBuffer::ConsumeValidAction(double NowSec, FGameplayTag& OutAction)
{
    int32 BestIndex = INDEX_NONE;
    int32 BestPriority = TNumericLimits<int32>::Lowest();

    for (int32 Idx = 0; Idx < Queue.Num(); )
    {
        if ((NowSec - Queue[Idx].TimestampSec) > BufferWindowSec)
        {
            Queue.RemoveAt(Idx);
            continue;
        }
        if (Queue[Idx].Priority > BestPriority)
        {
            BestPriority = Queue[Idx].Priority;
            BestIndex = Idx;
        }
        ++Idx;
    }

    if (BestIndex == INDEX_NONE)
    {
        return false;
    }

    OutAction = Queue[BestIndex].ActionTag;
    Queue.RemoveAt(BestIndex);
    return true;
}

bool UCombatInputBuffer::CanCoyoteJump(double LastGroundedSec, double NowSec) const
{
    return (NowSec >= LastGroundedSec) && ((NowSec - LastGroundedSec) <= CoyoteWindowSec);
}

void UCombatInputBuffer::ClearBuffer()
{
    Queue.Reset();
}
