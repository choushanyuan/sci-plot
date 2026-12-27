# @figsize 8.2 6.4
suppressPackageStartupMessages({library(tidyverse); library(ggstar)})
if (!exists("is.waive", mode = "function")) is.waive <- function(x) inherits(x, "waiver")
df <- data.frame(
  Gender = c(rep("Men", 7), rep("Women", 7)),
  Candy = c(52, 59), Flowers = c(56, 19), Jewelry = c(30, 14), GreetingCards = c(37, 43),
  EveningOut = c(33, 29), Clothing = c(20, 24), GiftCards = c(18, 24)
) %>% pivot_longer(-Gender)
df$name <- factor(df$name, levels = rev(c("Candy", "GreetingCards", "Flowers", "EveningOut", "Jewelry", "Clothing", "GiftCards")))
# Note: ensure Men/Women ordering gives Men heart purple on left and Women pink on right or as book
df$Gender <- factor(df$Gender, levels = c("Men", "Women"))
df_text <- df %>% select(-Gender) %>% group_by(name) %>% summarise(across(everything(), ~ mean(.x, na.rm = TRUE)), .groups = "drop")
add_percent <- function(x) paste0(x, "%")
p <- df %>% ggplot(aes(value, name, group = name)) +
  geom_line(color = "grey30") +
  ggstar::geom_star(aes(fill = Gender), starshape = 16, size = 8, show.legend = TRUE) +
  geom_text(aes(label = value), size = 3.5, color = "white") +
  geom_text(data = df_text, aes(label = name, x = value), nudge_y = 0.4, size = 4, color = "black") +
  scale_fill_manual(values = c("#663399", "#FF69B4")) +
  scale_x_continuous(expansion(mult = c(0.5, 0.5)), labels = add_percent,
                     limits = c(0, 60), breaks = c(0, 10, 20, 30, 40, 50, 60)) +
  theme(axis.text.y = element_blank(), axis.text.x = element_text(color = "black", face = "bold"),
        axis.ticks = element_blank(), axis.title = element_blank(),
        panel.background = element_blank(), plot.background = element_blank(),
        plot.margin = unit(c(0.5, 0.5, 0.5, 0.5), "cm"))
print(p)
