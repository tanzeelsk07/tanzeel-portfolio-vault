#include "CombatInputBuffer.h"

void UCombatInputBuffer::QueueAction(FGameplayTag Action, double NowSec)
{
    Queue.Add({ Action, NowSec });
}

bool UCombatInputBuffer::ConsumeValidAction(double NowSec, FGameplayTag& OutAction)
{
    while (Queue.Num() > 0)
    {
        const FBufferedAction Item = Queue[0];
        Queue.RemoveAt(0);
        if ((NowSec - Item.TimestampSec) <= BufferWindowSec)
        {
            OutAction = Item.ActionTag;
            return true;
        }
    }
    return false;
}

bool UCombatInputBuffer::CanCoyoteJump(double LastGroundedSec, double NowSec) const
{
    return (NowSec - LastGroundedSec) <= CoyoteWindowSec;
}
