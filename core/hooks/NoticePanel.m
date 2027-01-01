// One nonactivating history window. Only the receiver writes to stdin.
#import <AppKit/AppKit.h>
#import <QuartzCore/QuartzCore.h>
#include <unistd.h>

static NSPanel *panel;
static NSTextView *history;
static BOOL russian;
static NSInteger count;

static void buildPanel(NSScreen *screen) {
    NSRect area = NSInsetRect(screen.visibleFrame, 18, 30);
    CGFloat width = MIN(610, NSWidth(area));
    CGFloat height = MIN(530, NSHeight(area));
    NSRect frame = NSMakeRect(NSMaxX(area) - width, NSMaxY(area) - height, width, height);
    panel = [[NSPanel alloc] initWithContentRect:frame
        styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable |
                  NSWindowStyleMaskResizable | NSWindowStyleMaskNonactivatingPanel
        backing:NSBackingStoreBuffered defer:NO];
    panel.title = russian ? @"Agent Harness · Планируемые поручения" :
                            @"Agent Harness · Planned delegations";
    panel.releasedWhenClosed = NO;
    panel.restorable = NO;
    panel.hidesOnDeactivate = NO;
    panel.floatingPanel = YES;
    panel.level = NSFloatingWindowLevel;
    panel.collectionBehavior = NSWindowCollectionBehaviorCanJoinAllSpaces |
                               NSWindowCollectionBehaviorFullScreenAuxiliary;
    panel.contentMinSize = NSMakeSize(360, 180);
    NSScrollView *scroll = [NSTextView scrollableTextView];
    panel.contentView = scroll;
    history = scroll.documentView;
    history.editable = NO;
    history.textContainerInset = NSMakeSize(14, 14);
}

static void present(NSString *line) {
    NSString *label = russian ? @"Уведомление" : @"Notice";
    NSString *title = [NSString stringWithFormat:@"%@ %ld\n", label, (long)++count];
    NSMutableAttributedString *entry = [[NSMutableAttributedString alloc]
        initWithString:title attributes:@{
            NSFontAttributeName: [NSFont boldSystemFontOfSize:16],
            NSForegroundColorAttributeName: NSColor.systemBlueColor
        }];
    NSString *body = [line stringByReplacingOccurrencesOfString:@" | " withString:@"\n"];
    [entry appendAttributedString:[[NSAttributedString alloc]
        initWithString:[body stringByAppendingString:@"\n\n"] attributes:@{
            NSFontAttributeName: [NSFont systemFontOfSize:14],
            NSForegroundColorAttributeName: NSColor.textColor
        }]];
    [history.textStorage insertAttributedString:entry atIndex:0];
    [history scrollRangeToVisible:NSMakeRange(0, 1)];
    [panel orderFrontRegardless];
    [panel display];
    [CATransaction flush];
}

// Sample on the main thread after AppKit has processed window-server events.
// Visibility means at least some window area was visible, not human receipt.
static void receiveLines(void) {
    puts("ready");
    char *buffer = NULL;
    size_t capacity = 0;
    ssize_t length;
    while ((length = getline(&buffer, &capacity, stdin)) > 0) {
        @autoreleasepool {
            if (buffer[length - 1] != '\n') break;
            NSString *line = [[NSString alloc] initWithBytes:buffer length:length - 1
                                                   encoding:NSUTF8StringEncoding];
            if (!line) break;
            dispatch_sync(dispatch_get_main_queue(), ^{ present(line); });
            __block BOOL visible = NO;
            for (int attempt = 0; attempt < 6 && !visible; attempt++) {
                usleep(50000);
                dispatch_sync(dispatch_get_main_queue(), ^{
                    visible = panel.visible && panel.onActiveSpace && panel.screen &&
                              (panel.occlusionState & NSWindowOcclusionStateVisible);
                });
            }
            puts(visible ? "visible" : "hidden");
        }
    }
    free(buffer);
    dispatch_async(dispatch_get_main_queue(), ^{ [NSApp terminate:nil]; });
}

int main(int argc, const char *argv[]) {
    @autoreleasepool {
        setbuf(stdout, NULL);
        russian = argc == 2 && !strcmp(argv[1], "ru");
        [NSApplication sharedApplication];
        if (![NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory] ||
            !NSScreen.mainScreen) return 1;
        buildPanel(NSScreen.mainScreen);
        dispatch_async(dispatch_get_main_queue(), ^{
            dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^{
                receiveLines();
            });
        });
        [NSApp run];
    }
    return 0;
}
